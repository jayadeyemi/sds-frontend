import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).parents[1] / "packaging" / "curate_syft_sbom.py"
SPEC = importlib.util.spec_from_file_location("curate_syft_sbom", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def component(name, version, purl, found_by, package_type, metadata_type, path):
    return {
        "bom-ref": purl + "?package-id=test",
        "name": name,
        "version": version,
        "purl": purl,
        "properties": [
            {"name": "syft:package:foundBy", "value": found_by},
            {"name": "syft:package:type", "value": package_type},
            {"name": "syft:package:metadataType", "value": metadata_type},
            {"name": "syft:location:0:path", "value": path},
        ],
    }


def fixture():
    php = component("php", "8.2.33", "pkg:generic/php@8.2.33", "php-interpreter-cataloger", "binary", "binary-signature", "/usr/local/bin/php")
    false_curl = component("curl", "8.2.33", "pkg:generic/curl@8.2.33", "php-interpreter-cataloger", "binary", "binary-signature", "/usr/local/lib/php/extensions/no-debug-non-zts-20220829/curl.so")
    debs = [
        component(name, "7.88.1", f"pkg:deb/debian/{name}@7.88.1", "dpkg-db-cataloger", "deb", "dpkg-db-entry", "/var/lib/dpkg/status")
        for name in ("curl", "libcurl4", "libcurl4-openssl-dev")
    ]
    return {
        "components": [php, false_curl, *debs],
        "dependencies": [{"ref": php["bom-ref"], "dependsOn": [false_curl["bom-ref"]]}],
    }


class SbomCurationTests(unittest.TestCase):
    def test_removes_only_false_php_curl_component_and_preserves_real_packages(self):
        corrected, record = MODULE.curate(fixture())
        self.assertEqual([item["name"] for item in corrected["components"]].count("curl"), 1)
        self.assertEqual(corrected["dependencies"][0]["dependsOn"], [])
        self.assertEqual(record["removed"]["version"], "8.2.33")
        self.assertEqual(record["retainedDebianPackages"], ["curl", "libcurl4", "libcurl4-openssl-dev"])

    def test_refuses_to_modify_an_unexpected_sbom(self):
        document = fixture()
        document["components"] = [item for item in document["components"] if item["name"] != "libcurl4"]
        with self.assertRaisesRegex(ValueError, "retained Debian libcurl4"):
            MODULE.curate(document)
