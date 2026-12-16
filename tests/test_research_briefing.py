"""Check the briefing and CSV logic, including formula-injection safeguards."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"


class ResearchBriefingTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js required for JavaScript checks")
    def test_csv_and_recency(self):
        script = """
const assert = require('node:assert/strict');
const {csvCell,csvText,isRecent}=require(process.argv[1]);
assert.equal(csvCell('=1+1'), '"\\'=1+1"');
assert.equal(csvCell('  @foo'), '"\\'  @foo"');
assert.equal(csvCell('a,b"c'), '"a,b""c"');
assert.equal(csvCell(null), '""');
assert.ok(csvText([['value']]).startsWith('\\uFEFF'));
const now=Date.parse('2026-12-16T01:00:00Z');
assert.equal(isRecent('2026-12-15T01:00:00Z',now,7),true);
assert.equal(isRecent('2026-12-17T01:00:00Z',now,7),false);
assert.equal(isRecent('2026-12-01T01:00:00Z',now,7),false);
assert.equal(isRecent('',now,7),false);
"""
        subprocess.run(["node", "-e", script, str(ROOT / "research-briefing.js")], check=True)

    def test_publication_assets_and_scope(self):
        generator = (ROOT / "build_seo_pages.py").read_text(encoding="utf-8")
        js = (ROOT / "research-briefing.js").read_text(encoding="utf-8")
        self.assertIn('data-financial-context=', generator)
        self.assertIn('data-source-url=', generator)
        self.assertIn('if path == "project-lifecycles.html"', generator)
        self.assertIn('.lc-card[data-kind="published"]', js)
        self.assertIn('!c.hidden', js)
        self.assertIn('No automatic alerts', js)


if __name__ == "__main__":
    unittest.main()
