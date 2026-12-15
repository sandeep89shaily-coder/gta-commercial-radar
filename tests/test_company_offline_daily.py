"""The daily company worklist is local-only, with no automatic source approvals."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gta_lifecycle_organization_registry import run_review
from gta_daily_result_archive import _source_files

class OfflineCompanyReviewTests(unittest.TestCase):
    def test_no_network_and_no_private_details_in_daily_archive(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"
            editorial = root / "editorial"
            editorial.mkdir(parents=True)
            results = Path(d) / "results"
            (editorial / "company-public-directory-names.json").write_text(
                json.dumps({"names":["Example Ltd", "Pending Ltd"]}), encoding="utf-8")
            day = dt.date(2026, 12, 15)
            (editorial / "company-wikidata-cache-seed.json").write_text(json.dumps({
                "example ltd":{"checked":day.isoformat(),"rows":[{
                    "name":"Example Ltd","website":"https://example.com/",
                    "careers":None,"evidence":"https://www.wikidata.org/wiki/Q1"}]}}), encoding="utf-8")
            source = {"counts":{"registered_projects":1,"automated_sources_approved":0},
                      "documents":[], "organizations":[
                      {"name":name,"project_ids":["LC-1"],"document_ids":[]}
                      for name in ("Example Ltd","Pending Ltd")]}
            with patch("gta_lifecycle_organization_registry.extract", return_value=source), \
                    patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")):
                summary = run_review(results, root=root, today=day)
            self.assertFalse(summary["directory_live_requested"])
            self.assertEqual(summary["directory_counts"]["newly_checked"], 0)
            self.assertEqual(summary["directory_counts"]["pending"], 1)
            self.assertEqual(summary["endpoint_counts"]["labels_with_endpoint_evidence"], 1)
            self.assertEqual(summary["endpoint_counts"]["approved_sources"], 0)
            self.assertFalse(summary["publication"])
            self.assertFalse(summary["outreach_authorized"])
            status = results / "GTA_RADAR_COMPANY_ORGANIZATION_STATUS.json"
            self.assertEqual(json.loads(status.read_text(encoding="utf-8")), summary)
            self.assertNotIn("example.com",status.read_text(encoding="utf-8"))
            self.assertEqual([str(rel) for _,rel in _source_files(results)],
                             [status.name])

if __name__ == "__main__":
    unittest.main()
