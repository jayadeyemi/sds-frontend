import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ContainerContractTests(unittest.TestCase):
    def test_base_image_and_runtime_user_are_immutable(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        from_lines = [line for line in dockerfile.splitlines() if line.startswith("FROM ")]
        self.assertGreaterEqual(len(from_lines), 4)
        for line in from_lines[:2]:
            self.assertRegex(line, r"^FROM .+@sha256:[0-9a-f]{64}(?: AS [a-z-]+)?$")
        self.assertEqual("FROM runtime-base AS debug", from_lines[-2])
        self.assertEqual("FROM runtime-base AS runtime", from_lines[-1])
        self.assertIn("USER 10001:10001", dockerfile)
        self.assertIn("EXPOSE 8080", dockerfile)
        self.assertIn("ARG SOURCE_DATE_EPOCH", dockerfile)
        self.assertIn("SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH}", dockerfile)
        self.assertIn('test -n "${SOURCE_DATE_EPOCH}"', dockerfile)
        self.assertNotRegex(dockerfile, re.compile(r"\b(latest|sudo)\b"))

    def test_make_builds_use_the_committed_source_epoch(self):
        makefile = (ROOT / "Makefile").read_text()
        self.assertIn('SOURCE_REVISION ?= $(shell git rev-parse HEAD)', makefile)
        self.assertIn('git show -s --format=%ct "$(SOURCE_REVISION)"', makefile)
        self.assertIn('--build-arg "SOURCE_REVISION=$(SOURCE_REVISION)"', makefile)
        self.assertIn('--build-arg "SOURCE_DATE_EPOCH=$(SOURCE_DATE_EPOCH)"', makefile)

    def test_debug_target_is_explicitly_non_deployable(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        makefile = (ROOT / "Makefile").read_text()
        self.assertIn('io.openstack-hub.sds.deployable="false"', dockerfile)
        self.assertIn("--target debug --tag", makefile)
        tracked = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            check=True,
            capture_output=True,
        ).stdout.split(b"\0")
        manifests = [
            ROOT / item.decode()
            for item in tracked
            if item.endswith((b".yaml", b".yml")) and (ROOT / item.decode()).is_file()
        ]
        for manifest in manifests:
            self.assertNotIn("packaging-debug", manifest.read_text(errors="ignore"))

    def test_runtime_configuration_is_not_baked_into_image(self):
        ignored = {
            line.strip()
            for line in (ROOT / ".dockerignore").read_text().splitlines()
            if line.strip() and not line.startswith("#")
        }
        self.assertIn("omeka/SDS_2_0/omekaS_v_4_1_1/config/local.config.php", ignored)
        self.assertIn("omeka/SDS_2_0/omekaS_v_4_1_1/config/database.ini", ignored)
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertIn("/run/omeka/local.config.php", dockerfile)
        self.assertIn("/run/omeka/database.ini", dockerfile)

    def test_substitution_script_uses_locked_tree_digests(self):
        script = (ROOT / "packaging/apply-substitutions.sh").read_text()
        digests = re.findall(r"[0-9a-f]{64}", script)
        self.assertEqual(2, len(digests))
        self.assertIn("tar -C", script)

    def test_package_manager_timestamp_artifacts_are_removed(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        for package in (
            "libaprutil1-dbd-sqlite3=1.6.3-3+deb13u1",
            "libaprutil1-ldap=1.6.3-3+deb13u1",
            "libaprutil1t64=1.6.3-3+deb13u1",
        ):
            self.assertIn(package, dockerfile)
        for path in (
            "/var/cache/ldconfig/aux-cache",
            "/var/log/alternatives.log",
            "/var/log/apt/history.log",
            "/var/log/apt/term.log",
            "/var/log/dpkg.log",
        ):
            self.assertIn(path, dockerfile)
        self.assertRegex(
            dockerfile,
            re.compile(r"RUN ldconfig.*?rm -f /var/cache/ldconfig/aux-cache", re.DOTALL),
        )

    def test_media_policy_is_fixed_and_reviewable(self):
        policy = (ROOT / "packaging" / "imagemagick-policy.xml").read_text()
        dockerfile = (ROOT / "Dockerfile").read_text()
        self.assertIn('pattern="{BMP,GIF,ICO,JP2,PNG,TIFF,WEBP}"', policy)
        self.assertIn('rights="read|write" pattern="JPEG"', policy)
        self.assertIn('pattern="{HEIC,AVIF}"', policy)
        self.assertIn('pattern="{PS,PS2,PS3,EPS,PDF,XPS}"', policy)
        self.assertIn('pattern="*"', policy)
        for resource in ("memory", "map", "disk", "area", "width", "height", "time"):
            self.assertIn(f'name="{resource}"', policy)
        self.assertIn(
            "COPY packaging/imagemagick-policy.xml /etc/ImageMagick-7/policy.xml",
            dockerfile,
        )
        self.assertNotRegex(dockerfile, re.compile(r"MAGICK_CONFIGURE_PATH|MAGICK_SECURITY_POLICY"))


if __name__ == "__main__":
    unittest.main()
