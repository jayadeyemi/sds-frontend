import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ContainerContractTests(unittest.TestCase):
    def test_base_image_and_runtime_user_are_immutable(self):
        dockerfile = (ROOT / "Dockerfile").read_text()
        from_lines = [line for line in dockerfile.splitlines() if line.startswith("FROM ")]
        self.assertGreaterEqual(len(from_lines), 2)
        for line in from_lines:
            self.assertRegex(line, r"^FROM .+@sha256:[0-9a-f]{64}(?: AS [a-z-]+)?$")
        self.assertIn("USER 10001:10001", dockerfile)
        self.assertIn("EXPOSE 8080", dockerfile)
        self.assertNotRegex(dockerfile, re.compile(r"\b(latest|sudo)\b"))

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
        for path in (
            "/var/cache/ldconfig/aux-cache",
            "/var/log/alternatives.log",
            "/var/log/apt/history.log",
            "/var/log/apt/term.log",
            "/var/log/dpkg.log",
        ):
            self.assertIn(path, dockerfile)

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
