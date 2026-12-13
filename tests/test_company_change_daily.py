import json
import tempfile
import unittest
from pathlib import Path
from gta_company_change_daily import website_delta, hiring_delta, run

class CompanyChanges(unittest.TestCase):
    def test_baseline_and_noise(self):
        old, signals, status = website_delta(None,"<nav>Home</nav><p>Our company</p>")
        self.assertEqual((signals,status),([],"BASELINE"))
        _, signals, status = website_delta(old,"<nav>New links</nav><p>Our company</p>")
        self.assertEqual((signals,status),([],"UNCHANGED"))
        _, signals, status = website_delta(old,"<p>Our company</p><p>New factory expansion in Ontario</p>")
        self.assertEqual(status,"CHANGED")
        self.assertIn("expansion",signals[0]["tags"])

    def test_hiring_province_and_idempotency(self):
        rows = [{"id":"a","province":"ON","title":"Automation engineer"},
                {"id":"b","province":"AB","title":"Plant manager"}]
        old, _, _ = hiring_delta(None,json.dumps({"jobs":[]}))
        state, signals, _ = hiring_delta(old,json.dumps({"jobs":rows}))
        self.assertEqual(list(state),["a"])
        self.assertEqual(len(signals),1)
        self.assertEqual(hiring_delta(state,json.dumps({"jobs":rows}))[1],[])
        self.assertEqual(hiring_delta(state,json.dumps({"jobs":[]}))[1][0]["change"],"no_longer_listed_unverified")

    def test_failure_preserves_baseline_and_blocks_alberta(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            reg = p / "registry.json"
            common = dict(employer="Test",kind="website",permission="approved",
                          permission_evidence="fixture",url="https://example.com/news")
            reg.write_text(json.dumps({"sources":[dict(common,id="on",province="ON"),
                                                  dict(common,id="ab",province="AB")]}))
            first = run(p,reg,lambda *_:"<p>Factory</p>")
            self.assertEqual(first["verified_employers"],1)
            def fail(*_):
                raise ValueError("test failure")
            second = run(p,reg,fail)
            self.assertEqual(second["verified_employers"],0)
            self.assertEqual(second["signals"],[])
            third = run(p,reg,lambda *_:"<p>Factory</p><p>New production line</p>")
            self.assertEqual(len(third["signals"]),1)
            self.assertEqual(third["sources"][1]["status"],"BLOCKED_UNAPPROVED_OR_INVALID")

    def test_no_registry(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            self.assertEqual(run(p,p/"missing.json")["status"],"NO_VERIFIED_SOURCES")

if __name__ == "__main__":
    unittest.main()
