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

    def test_duplicate_normalized_jobs_preserve_previous_baseline(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            reg = p / "registry.json"
            source = dict(id="jobs", employer="Test", kind="hiring_json",
                          permission="approved", permission_evidence="fixture",
                          province="ON", url="https://example.com/jobs")
            reg.write_text(json.dumps({"sources":[source]}))
            first = {"id":"a","province":"ON","title":"Engineer"}
            second = {"id":"b","province":"ON","title":"Maintenance technician"}
            run(p, reg, lambda *_: json.dumps({"jobs":[first]}))
            before = (p / "COMPANY_CHANGE_STATE.json").read_bytes()
            bad = run(p, reg, lambda *_: json.dumps({"jobs":[first,dict(first,province="AB")]}))
            self.assertEqual(bad["sources"][0]["reason"], "DUPLICATE_NORMALIZED_JOB_ID")
            self.assertEqual((p / "COMPANY_CHANGE_STATE.json").read_bytes(), before)
            resumed = run(p, reg, lambda *_: json.dumps({"jobs":[first,second]}))
            self.assertEqual([s["job_id"] for s in resumed["signals"]], ["b"])

    def test_malformed_job_identifier_is_rejected(self):
        for identifier in (True, "  ", ["a"]):
            with self.subTest(identifier=identifier), self.assertRaises(ValueError):
                hiring_delta(None,json.dumps({"jobs":[
                    {"id":identifier,"province":"ON","title":"Engineer"}]}))

    def test_no_registry(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            self.assertEqual(run(p,p/"missing.json")["status"],"NO_VERIFIED_SOURCES")
            status = json.loads((p / "GTA_RADAR_COMPANY_CHANGE_STATUS.json").read_text())
            self.assertEqual(status["status"], "NO_VERIFIED_SOURCES")
            self.assertEqual(status["registered_sources"], 0)
            self.assertEqual(status["verified_employers"], 0)
            self.assertEqual(status["signal_count"], 0)

    def test_archive_summary_excludes_registry_and_raw_source_details(self):
        from gta_daily_result_archive import _source_files
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            registry = p / "COMPANY_CHANGE_SOURCES.json"
            registry.write_text(json.dumps({"sources":[{
                "id":"one","employer":"Example","province":"ON","kind":"website",
                "permission":"approved","permission_evidence":"local evidence marker",
                "url":"https://example.com/news?token=example"}]}))
            run(p, registry, lambda *_: "<p>Factory</p>")
            run(p, registry, lambda *_: "<p>Factory</p><p>New factory expansion</p>")
            status = (p / "GTA_RADAR_COMPANY_CHANGE_STATUS.json").read_text()
            self.assertEqual(json.loads(status)["signal_count"], 1)
            for private in ("example.com", "local evidence marker", "New factory expansion", "token"):
                self.assertNotIn(private, status)
            self.assertEqual([str(rel) for _, rel in _source_files(p)],
                             ["GTA_RADAR_COMPANY_CHANGE_STATUS.json"])

if __name__ == "__main__":
    unittest.main()
