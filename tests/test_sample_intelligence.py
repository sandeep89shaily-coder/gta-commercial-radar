"""Validate the free sample uses approved, dated evidence and safe exports."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
from sample_intelligence import generate_sample, SAMPLE_IDS, REPORT, CSV, safe_cell


def sample_rows():
    # Use the retained original release snapshots, not the rotating live feed.
    archive = ROOT.parent / "editorial/project_archive"
    result = []
    for snapshot in ("release-2026-12-15-current-day-industrial-infrastructure",
                     "release-2026-12-15-mining-and-recent-tenders"):
        result.extend(json.loads((archive / snapshot / "opportunities.json").read_text(encoding="utf-8-sig"))["records"])
    return result


class SampleIntelligenceTests(unittest.TestCase):
    def test_production_examples_and_disclosures(self):
        rows = sample_rows()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            card = generate_sample(rows, out, lambda r: "projects/" + r["id"].split(":")[-1] + ".html", set(SAMPLE_IDS))
            self.assertIn("No registration", card)
            self.assertIn("download", card)
            html = (out / REPORT).read_text(encoding="utf-8")
            for phrase in ("Algoma Steel", "Oro-Medonte", "GFG Resources", "2026-12-15",
                           "1,700,000,000", "30,848,956.80", "6,500,000", "not confirmed open bids",
                           "Original public evidence", "Save as PDF"):
                self.assertIn(phrase, html)
            with (out / CSV).open(encoding="utf-8-sig", newline="") as f:
                data = list(csv.DictReader(f))
            self.assertEqual(len(data), 3)
            self.assertTrue(all(r["Original source"].startswith("https://") for r in data))
            self.assertEqual(safe_cell("=1+1"), "'=1+1")
            self.assertEqual(safe_cell("  @formula"), "'  @formula")

    def test_reject_unapproved_and_protect_nonpublic_contacts(self):
        rows = sample_rows()
        row = next(r for r in rows if r["id"] == SAMPLE_IDS[0])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertEqual(generate_sample([dict(row, approved_for_publication=False)], out, lambda r: "test.html", set()), "")
            self.assertFalse((out / REPORT).exists())
            generate_sample([row], out, lambda r: "test.html", set())
            html = (out / REPORT).read_text(encoding="utf-8")
            self.assertNotIn(row["public_contact"], html)


if __name__ == "__main__":
    unittest.main()
