"""Check the curated photo presentation without external network requests."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
from project_photos import PHOTOS, CONTEXT_PHOTOS, context_candidates, photo_markup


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

    def test_expanded_photo_identity_and_license(self):
        import json
        from urllib.parse import urlparse
        records = json.loads((ROOT / "website/data/opportunities.json").read_text(encoding="utf-8"))["records"]
        pickering = next(r for r in records if r["id"] == "lifecycle:LC-164")
        self.assertIn("Pickering Nuclear Refurbishment", pickering["title"])
        archive = json.loads((ROOT / "editorial/project_archive/release-2026-12-09-final-nineteen-lifecycle/opportunities.json").read_text(encoding="utf-8"))["records"]
        self.assertIn("Kakabeka Falls", next(r for r in archive if r["id"] == "lifecycle:LC-168")["title"])
        index = (ROOT / "website/original-50-projects.html").read_text(encoding="utf-8")
        self.assertIn("<td>C011</td><td><strong>Bruce Power Major Component Replacement", index)
        self.assertIn("<td>C037</td><td><strong>R.H. Saunders Generating Station Refurbishment", index)
        for key in ("lifecycle:LC-164", "C011", "C037"):
            photo = PHOTOS[key]
            self.assertEqual(urlparse(photo["source"]).hostname, "commons.wikimedia.org")
            self.assertEqual(urlparse(photo["url"]).hostname, "thumb.wikimedia.org")
            self.assertIn("creativecommons.org/licenses/by", photo["license"])
            self.assertIn("Existing", photo["caption"])
            self.assertIn("not current", photo["caption"])
        self.assertEqual(len({p["name"] for p in PHOTOS.values()}), len(PHOTOS))

    def test_additional_representative_photos_are_relevant(self):
        samples = [
            ({"company": "City of Hamilton", "title": "Municipal facilities"}, "hamilton-city-hall"),
            ({"company": "City of Ottawa", "title": "Facility renewal"}, "ottawa-city-hall"),
            ({"company": "City of London", "title": "Municipal facilities"}, "london-city-hall"),
            ({"title": "Patient care tower"}, "hospital-context"),
            ({"title": "Highway 401 widening"}, "highway-context"),
            ({"title": "Transformer station upgrade"}, "substation-context"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project-images").mkdir()
            for row, key in samples:
                self.assertIn(key, context_candidates(row))
                item = CONTEXT_PHOTOS[key]
                (root / "project-images" / (item["name"] + ".jpg")).write_bytes(b"test")
                markup = photo_markup("unmatched", root, row)
                self.assertIn("representative context", markup)
                self.assertIn(item["license"], markup)
                self.assertIn(item["caption"], markup)
            self.assertEqual(context_candidates({"company": "Private factory", "city": "Hamilton", "title": "Expansion"}), [])

    def test_homepage_customer_routes(self):
        home = (ROOT / "website/index.html").read_text(encoding="utf-8")
        self.assertIn('action="./project-lifecycles.html" method="get" class="home-intelligence-search"', home)
        self.assertIn('name="q"', home)
        self.assertIn("Find your next business opportunity earlier.", home)
        self.assertIn('href="./project-lifecycles.html">Explore all commercial intelligence', home)
        self.assertIn('href="./request-sample.html">View free sample and CSV downloads', home)


if __name__ == "__main__":
    unittest.main()
