"""Check the curated photo presentation without external network requests."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
from project_photos import PHOTOS, photo_markup


class TestProjectPhotos(unittest.TestCase):
    def test_exact_identity_and_local_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(photo_markup("C036", root), "")
            for identity, item in PHOTOS.items():
                path = root / "project-images" / (item["name"] + ".jpg")
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"test")
                markup = photo_markup(identity, root)
                self.assertIn('src="/project-images/', markup)
                self.assertIn('loading="lazy"', markup)
                self.assertIn(item["credit"], markup)
                self.assertIn(item["license"], markup)
                self.assertIn(item["caption"], markup)
            self.assertEqual(photo_markup("LC-unknown", root), "")
            self.assertEqual(photo_markup("lifecycle:LC-168", root), photo_markup("C036", root))
            self.assertIn("not the proposed mill expansion", photo_markup("lifecycle:LC-389", root))

    def test_homepage_customer_routes(self):
        home = (ROOT / "website/index.html").read_text(encoding="utf-8")
        self.assertIn('class="customer-routes"', home)
        self.assertIn("Find your next business opportunity earlier", home)
        self.assertIn('href="./request-sample.html">Request a tailored sample', home)


if __name__ == "__main__":
    unittest.main()
