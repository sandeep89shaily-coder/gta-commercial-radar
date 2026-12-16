"""Incremental presentation must not truncate research matching, exports or maps."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
import build_seo_pages as seo


class DirectoryDisplayTests(unittest.TestCase):
    def test_all_cards_are_server_rendered(self):
        rows = [{"id": f"test-{i}", "title": f"Pump station {i}", "company": "Example",
                 "city": "Ottawa", "stage": "Planning", "source_date": "2026-12-15",
                 "scope": "Pumps", "source_url": "https://example.org"} for i in range(53)]
        markup = seo.lifecycle_dossiers(rows, set())
        self.assertEqual(markup.count('data-kind="published"'), 53)
        self.assertIn('id="lc-load-controls" hidden', markup)
        self.assertIn('id="lc-display-count"', markup)
        self.assertNotIn("lc-beyond-window", markup)
        js = (ROOT / "research-briefing.js").read_text(encoding="utf-8")
        self.assertIn("!c.hidden", js)
        self.assertNotIn("lc-beyond-window", js)

    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_display_window_boundaries(self):
        script = """
const assert = require('node:assert/strict');
const {displayWindow:w}=require(process.argv[1]);
assert.deepEqual(w(540,24,'grid'),{shown:24,more:true});
assert.deepEqual(w(53,48,'list'),{shown:48,more:true});
assert.deepEqual(w(53,72,'list'),{shown:53,more:false});
assert.deepEqual(w(0,24,'grid'),{shown:0,more:false});
assert.deepEqual(w(24,24,'grid'),{shown:24,more:false});
assert.deepEqual(w(540,24,'map'),{shown:540,more:false});
"""
        subprocess.run(["node", "-e", script, str(ROOT / "lifecycle-dashboard.js")], check=True)


if __name__ == "__main__":
    unittest.main()
