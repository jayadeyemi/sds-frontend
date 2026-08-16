import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OMEKA = ROOT / "omeka/SDS_2_0/omekaS_v_4_1_1"

PRODUCT_HASHES = {
    "omeka/SDS_2_0/omekaS_v_4_1_1/application/Module.php": "e8407db4c8fad95afcc5ad1e769c4ae59ef52c1a8389b819a5400eb52c15f183",
    "omeka/SDS_2_0/omekaS_v_4_1_1/composer.lock": "9131f55f1d4b232dc646af5931895eacbae4857b8f3a76790eaa4cb0dfe51724",
    "omeka/SDS_2_0/omekaS_v_4_1_1/config/local.config.php": "c28769b77ac5eb7598bf73e80b08cf4abe498b5f4a2aafc935a45a94ac95ea0c",
    "omeka/SDS Theme for Omeka S/SDS_theme/package-lock.json": "eb3e78ae1878c8fa7b8c5539017d122287e46b048968fcb428262edacc60a010",
    "omeka/SDS Core Code Files to Replace/application/config/module.config.php": "8660221891f6049ff772feab9a4ed2ab93076b78f0eba80614dca8ae9e4e622b",
    "omeka/SDS Core Code Files to Replace/application/src/Service/ViewHelper/MyDatabaseHelperFactory.php": "4906cf53cbd9860675b2eeb44d479e3e5e50b7171ef29fc19d2c5b49e26622f0",
    "omeka/SDS Core Code Files to Replace/application/src/Site/BlockLayout/MyDownloadsBlock.php": "f513839ba6afca1e0d7069347c7fc5f3f93cd79aeadce93eef047baf4e190ab4",
    "omeka/SDS Core Code Files to Replace/application/src/View/Helper/MyDatabaseHelper.php": "dddffa38676b29479ca4cd43b2fa2acd27f4917d5c26d933acb0480a6cea195b",
}


class UpstreamCharacterizationTests(unittest.TestCase):
    def test_product_files_match_locked_baseline(self):
        for relative, expected in PRODUCT_HASHES.items():
            actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            self.assertEqual(expected, actual, relative)

    def test_omeka_411_runtime_is_complete(self):
        self.assertTrue((OMEKA / "index.php").is_file())
        self.assertTrue((OMEKA / "vendor/autoload.php").is_file())
        composer = json.loads((OMEKA / "composer.lock").read_text())
        self.assertGreater(len(composer["packages"]), 50)

    def test_documented_sds_substitution_sources_exist(self):
        replacement_root = ROOT / "omeka/SDS Core Code Files to Replace"
        for relative in (
            "application/config/module.config.php",
            "application/src/Service/ViewHelper/MyDatabaseHelperFactory.php",
            "application/src/Site/BlockLayout/MyDownloadsBlock.php",
            "application/src/View/Helper/MyDatabaseHelper.php",
        ):
            self.assertTrue((replacement_root / relative).is_file(), relative)
            self.assertTrue((OMEKA / relative).parent.is_dir(), relative)
        self.assertTrue((ROOT / "omeka/SDS Theme for Omeka S/SDS_theme/config/theme.ini").is_file())

    def test_runtime_database_config_is_not_committed(self):
        self.assertFalse((OMEKA / "config/database.ini").exists())

    def test_oidc_http_dependencies_include_security_updates(self):
        lock = json.loads((OMEKA / "modules/OIDC/composer.lock").read_text())
        versions = {package["name"]: package["version"] for package in lock["packages"]}
        self.assertEqual("7.15.3", versions["guzzlehttp/guzzle"])
        self.assertEqual("2.13.0", versions["guzzlehttp/psr7"])
        installed = json.loads(
            (OMEKA / "modules/OIDC/vendor/composer/installed.json").read_text()
        )
        installed_versions = {
            package["name"]: package["version"]
            for package in installed["packages"]
        }
        self.assertEqual(versions["guzzlehttp/guzzle"], installed_versions["guzzlehttp/guzzle"])
        self.assertEqual(versions["guzzlehttp/psr7"], installed_versions["guzzlehttp/psr7"])


if __name__ == "__main__":
    unittest.main()
