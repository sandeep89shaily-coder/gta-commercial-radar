"""Representative photographs must be relevant, transparent and optional."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
from project_photos import PHOTOS, CONTEXT_PHOTOS, photo_choice, photo_markup, write_photo_map


class RepresentativePhotosTests(unittest.TestCase):
    def test_context_matching_and_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project-images").mkdir()
            for item in list(PHOTOS.values()) + list(CONTEXT_PHOTOS.values()):
                (root / "project-images" / (item["name"] + ".jpg")).write_bytes(b"test")
            toronto = {"id":"city-tender","company":"City of Toronto — Solid Waste Management Services",
                       "title":"Mobile generator supply","city":"Toronto"}
            self.assertEqual(photo_choice(toronto["id"], root, toronto)["name"], "toronto-city-hall")
            markup = photo_markup(toronto["id"], root, toronto)
            self.assertIn("Representative owner context", markup)
            self.assertIn("not the contract worksite", markup)
            self.assertIn("CC BY 2.0", markup)
            private = dict(toronto, id="private", company="Private factory")
            self.assertIsNone(photo_choice(private["id"], root, private))
            rail = {"id":"rail","company":"Metrolinx / Province of Ontario","title":"Transit extension"}
            self.assertEqual(photo_choice("rail", root, rail)["name"], "go-rail-context")
            sewage = dict(toronto, id="water", title="Wastewater treatment upgrade")
            self.assertEqual(photo_choice("water", root, sewage)["name"], "wastewater-context")
            self.assertEqual(photo_choice("lifecycle:LC-389", root, toronto)["name"], "algoma-steel")
            (root / "project-images/wastewater-context.jpg").unlink()
            self.assertEqual(photo_choice("water", root, sewage)["name"], "toronto-city-hall")
            choices = write_photo_map([toronto, private, rail, sewage], root)
            self.assertEqual(set(choices), {"city-tender","rail","water"})
            self.assertTrue((root / "project-photo-map.json").is_file())

    def test_sector_photos_match_substantive_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project-images").mkdir()
            cases = (
                ("Two CNC toolroom lathes", "cnc-context"),
                ("New electrical substation", "transformer-context"),
                ("Wind farm expansion", "wind-context"),
                ("Hospital redevelopment", "hospital-context"),
                ("Mineral exploration program", "mining-context"),
                ("Industrial warehouse expansion", "warehouse-context"),
                ("Manufacturing facility expansion", "manufacturing-context"),
            )
            for title, key in cases:
                item = CONTEXT_PHOTOS[key]
                (root / "project-images" / (item["name"] + ".jpg")).write_bytes(b"test")
                selected = photo_choice("fixture", root, {"title": title, "company": "Example owner"})
                self.assertEqual(selected["name"], key)
                self.assertIn("Representative", selected["caption"])
                self.assertIn("creativecommons.org/licenses/by-sa/", selected["license"])

    def test_missing_assets_omit_photo(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(photo_markup("city", Path(tmp), {"company":"City of Brampton"}), "")


if __name__ == "__main__":
    unittest.main()
