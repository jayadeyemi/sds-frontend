import hashlib
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PackagingContractTests(unittest.TestCase):
    def test_renderer_requires_database_and_oidc_inputs(self):
        renderer = (ROOT / "packaging/render-config.php").read_text()
        required = {
            "OMEKA_DB_USER",
            "OMEKA_DB_PASSWORD",
            "OMEKA_DB_NAME",
            "OMEKA_DB_HOST",
            "OMEKA_DB_PORT",
            "OMEKA_OIDC_CLIENT_ID",
            "OMEKA_OIDC_CLIENT_SECRET",
        }
        called = set(re.findall(r"input\('([A-Z0-9_]+)'\)", renderer))
        self.assertEqual(required, called)
        self.assertIn("_FILE are mutually exclusive", renderer)
        self.assertIn("chmod($temporary, 0600)", renderer)

    def test_renderer_keeps_secrets_out_of_status_output(self):
        renderer = (ROOT / "packaging/render-config.php").read_text()
        status = re.findall(r'fwrite\(STDOUT, "([^"]+)', renderer)
        self.assertEqual(["rendered database.ini and local.config.php\\n"], status)
        self.assertNotIn("client_secret' => ''", renderer)

    def test_entrypoint_does_not_mutate_product_sources(self):
        entrypoint = (ROOT / "packaging/entrypoint.sh").read_text()
        self.assertNotIn("sed ", entrypoint)
        self.assertNotIn("/var/www/html/config", entrypoint)
        self.assertIn("/run/omeka", entrypoint)

    def test_locked_substitution_sources_remain_unchanged(self):
        expected = {
            "application/config/module.config.php": "8660221891f6049ff772feab9a4ed2ab93076b78f0eba80614dca8ae9e4e622b",
            "application/src/Service/ViewHelper/MyDatabaseHelperFactory.php": "4906cf53cbd9860675b2eeb44d479e3e5e50b7171ef29fc19d2c5b49e26622f0",
            "application/src/Site/BlockLayout/MyDownloadsBlock.php": "f513839ba6afca1e0d7069347c7fc5f3f93cd79aeadce93eef047baf4e190ab4",
            "application/src/View/Helper/MyDatabaseHelper.php": "dddffa38676b29479ca4cd43b2fa2acd27f4917d5c26d933acb0480a6cea195b",
        }
        source = ROOT / "omeka/SDS Core Code Files to Replace"
        for relative, checksum in expected.items():
            self.assertEqual(checksum, hashlib.sha256((source / relative).read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
