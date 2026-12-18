"""Homepage fallback must contain only approved, dated build inputs."""
import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
import build_seo_pages as seo


class HomepageSnapshotTests(unittest.TestCase):
    def test_snapshot_counts_and_crawlable_records(self):
        rows = [
            {"id": str(i), "title": "Pump tender " + str(i), "company": "City",
             "city": "Brampton", "source_date": "2026-12-15", "scope": "Pumps",
             "stage": "Open public tender", "bid_deadline": "2026-12-20",
             "source_url": "https://example.org/tender"}
            for i in range(8)]
        lifecycle = [dict(rows[0], id="project", bid_deadline=None, stage="Planning")]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            page = out / "index.html"
            page.write_text("<!-- PUBLIC RESEARCH COUNTS --><!-- INITIAL APPROVED RECORDS --> <a>All lifecycle research <!-- FULL LIFECYCLE COUNT --></a><a>Detailed investigations <!-- FULL DOSSIER COUNT --></a>", encoding="utf-8")
            seo.render_homepage_snapshot(out, rows, lifecycle, [{}], (4, 1), dt.date(2026,12,15))
            markup = page.read_text(encoding="utf-8")
            self.assertEqual(markup.count("home-initial-card"), 6)
            self.assertIn("<strong>4</strong><span>Registered project identities", markup)
            self.assertIn("<strong>2</strong><span>Published lifecycle research records", markup)
            self.assertIn("All lifecycle research 2</a>", markup)
            self.assertIn("Detailed investigations 1</a>", markup)
            self.assertIn("not counts of open bids", markup)
            self.assertIn("Original issuer notice", markup)
            self.assertIn(seo.project_path(rows[7]), markup)
            self.assertNotIn(seo.project_path(rows[0]), markup)

    def test_empty_snapshot_and_feed_failure_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            page = out / "index.html"
            page.write_text("<!-- PUBLIC RESEARCH COUNTS --><!-- INITIAL APPROVED RECORDS -->", encoding="utf-8")
            seo.render_homepage_snapshot(out, [], [], [], None, dt.date(2026,12,15))
            self.assertIn("No eligible procurement records", page.read_text(encoding="utf-8"))
        js = (ROOT / "opportunities.js").read_text(encoding="utf-8")
        self.assertIn('document.querySelector("[data-initial-research]")', js)
        self.assertIn("interactive filters unavailable", js)


if __name__ == "__main__":
    unittest.main()
