#!/usr/bin/env python3

import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_IMAGE = "sds-oidc-https-fixture:python-3.12.11"


def generate_certificate(directory: Path):
    key = directory / "server.key"
    cert = directory / "server.crt"
    config = directory / "openssl.cnf"
    config.write_text(
        "[req]\n"
        "distinguished_name=dn\n"
        "x509_extensions=ext\n"
        "prompt=no\n"
        "[dn]\nCN=oidc-a\n"
        "[ext]\nsubjectAltName=DNS:oidc-a,DNS:oidc-b\n"
        "basicConstraints=critical,CA:TRUE\n"
        "keyUsage=critical,digitalSignature,keyCertSign\n"
    )
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-days", "1", "-config", str(config), "-keyout", str(key), "-out", str(cert),
        ],
        check=True,
        capture_output=True,
    )
    cert.chmod(0o644)
    key.chmod(0o600)
    return key, cert


def run_checked(command, **kwargs):
    return subprocess.run(command, cwd=ROOT, check=True, **kwargs)


def start_server(name, alias, peer_alias, network, key, cert):
    run_checked(
        [
            "docker", "run", "--detach", "--rm", "--read-only",
            "--name", name, "--network", network, "--network-alias", alias,
            "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777",
            "--volume", f"{ROOT / 'tests/oidc_https_server.py'}:/opt/oidc-server.py:ro",
            "--volume", f"{cert}:/opt/server.crt:ro",
            "--volume", f"{key}:/opt/server.key:ro",
            FIXTURE_IMAGE, "python3", "/opt/oidc-server.py",
            "--own", f"https://{alias}:8443",
            "--peer", f"https://{peer_alias}:8443",
            "--cert", "/opt/server.crt", "--key", "/opt/server.key",
        ],
        capture_output=True,
    )


def wait_for_servers(names):
    for _ in range(50):
        ready = []
        for name in names:
            probe = subprocess.run(
                [
                    "docker", "exec", name, "python3", "-c",
                    "import ssl, urllib.request; "
                    "urllib.request.urlopen('https://127.0.0.1:8443/ready', "
                    "context=ssl._create_unverified_context(), timeout=1).read()",
                ],
                cwd=ROOT,
                capture_output=True,
            )
            ready.append(probe.returncode == 0)
        if ready == [True, True]:
            return
        time.sleep(0.1)
    raise RuntimeError("OIDC fixture containers did not become ready")


def run_layout(image, cert, network, layout, module_root=None):
    base = "https://oidc-a:8443"
    module_mount = []
    if module_root:
        module_mount = ["--volume", f"{module_root}:/var/www/html/modules/OIDC:ro"]
    run_checked(
        [
            "docker", "run", "--rm", "--read-only", "--network", network,
            "--tmpfs", "/tmp:rw,uid=10001,gid=10001,mode=0700",
            "--volume", f"{ROOT / 'tests/oidc_https_fixture.php'}:/opt/oidc-https-fixture.php:ro",
            "--volume", f"{cert}:/opt/oidc-test-ca.pem:ro",
            *module_mount,
            "--env", f"OIDC_DISCOVERY_URL={base}/.well-known/openid-configuration?layout={layout}",
            "--env", f"OIDC_EXPECTED_ISSUER={base}",
            "--env", f"OIDC_REDIRECT_URL={base}/redirect-start",
            "--env", "OIDC_DIGEST_URL=https://oidc-b:8443/digest",
            "--entrypoint", "/usr/local/bin/php", image, "/opt/oidc-https-fixture.php",
        ]
    )


def main():
    image = os.environ.get("IMAGE")
    module_root = os.environ.get("OIDC_MODULE_ROOT")
    if not image:
        raise SystemExit("IMAGE must identify the production candidate image")
    run_checked([
        "docker", "build", "--file", "packaging/oidc-fixture.Dockerfile",
        "--tag", FIXTURE_IMAGE, "packaging",
    ])
    suffix = uuid.uuid4().hex[:12]
    network = f"sds-oidc-{suffix}"
    names = [f"sds-oidc-a-{suffix}", f"sds-oidc-b-{suffix}"]
    run_checked(["docker", "network", "create", network], capture_output=True)
    try:
        with tempfile.TemporaryDirectory(prefix="sds-oidc-") as raw_directory:
            key, cert = generate_certificate(Path(raw_directory))
            start_server(names[0], "oidc-a", "oidc-b", network, key, cert)
            start_server(names[1], "oidc-b", "oidc-a", network, key, cert)
            wait_for_servers(names)
            run_layout(image, cert, network, "same", module_root)
            run_layout(image, cert, network, "split", module_root)
    finally:
        subprocess.run(["docker", "rm", "--force", *names], cwd=ROOT, capture_output=True)
        subprocess.run(["docker", "network", "rm", network], cwd=ROOT, capture_output=True)
    print("same-host and separate-host OIDC HTTPS layouts passed")


if __name__ == "__main__":
    main()
