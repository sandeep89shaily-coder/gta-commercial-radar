"""Regression checks for mining hub classification and reciprocal links."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "website"))
try:
    import build_seo_pages as seo
finally:
    sys.path.pop(0)


class MiningSeoTests(unittest.TestCase):
    def row(self, title, scope=""):
        return {"id": title, "title": title, "scope": scope, "city": "Madoc",
                "source_date": "2026-12-11", "stage": "Research only"}

    def test_classification_distinguishes_quarry_from_material_purchases(self):
        self.assertEqual(seo.mining_category(self.row("Danford quarry dewatering")), "Quarries and aggregates")
        self.assertEqual(seo.mining_category(self.row("Winshear Gold exploration permits")), "Mineral exploration")
        self.assertEqual(seo.mining_category(self.row("Great Bear mine engineering")), "Mine development, operations and equipment")
        self.assertIsNone(seo.mining_category(self.row("Aggregate and screened topsoil pricing")))
        self.assertIsNone(seo.mining_category(self.row("Asphalt plant", "Aggregate receiving and drying")))

    def test_mining_hub_and_project_link_agree(self):
        row = self.row("Danford quarry dewatering")
        self.assertIn("industries/mining.html", seo.contextual_project_links(row))
        output = seo.mining_research([], [row])
        self.assertIn(seo.project_path(row), output)
        self.assertIn("Quarries and aggregates", output)
        self.assertIn("Dated project research from the archive", output)
        self.assertIn("not a purchase order", output)


    def test_specialist_context_links_existing_industries(self):
        for key in ("pumping-stations", "water-treatment", "equipment", "watermain-construction"):
            markup = seo.specialist_supplier_context(key)
            self.assertIn("Related industry research", markup)
            self.assertIn("industries/", markup)
        self.assertIn("drive package", seo.specialist_supplier_context("pumping-stations"))
        self.assertIn("cooperative purchasing", seo.specialist_supplier_context("water-treatment"))
        self.assertEqual(seo.specialist_supplier_context("mining"), "")
