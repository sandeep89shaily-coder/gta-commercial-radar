"""Regression checks for customer-local research tools."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
import build_seo_pages as seo


class WatchlistTests(unittest.TestCase):
    def test_directory_controls_and_approved_profile(self):
        row = {"id":"test","title":"Pump station","company":"Example","city":"Ottawa",
               "stage":"Planning","source_date":"2026-12-15","scope":"Pumps",
               "source_url":"https://example.org"}
        markup = seo.lifecycle_dossiers([row], set())
        for name in ("lc-watchlist", "lc-saved-only", "lc-save-search", "lc-restore-search", "lc-clear-saved", "lc-watch-status"):
            self.assertIn('id="'+name+'"', markup)
        self.assertIn("No account or email needed; no automatic notifications", markup)
        js = (ROOT / "lifecycle-dashboard.js").read_text(encoding="utf-8")
        for text in ("localStorage.getItem(STORAGE_KEY)", "localStorage.setItem(STORAGE_KEY", "localStorage.removeItem(STORAGE_KEY)", "url.origin === window.location.origin", 'card.dataset.kind !== "published"', "saved.has(profileKey(c))"):
            self.assertIn(text, js)
        self.assertIn('button.setAttribute("aria-pressed"', js)

if __name__ == "__main__":
    unittest.main()
