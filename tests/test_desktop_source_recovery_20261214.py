"""Dec 14 desktop regressions: no live fetches, paid AI, or public writes."""
import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path

from radar import choose_ckan_resource
from gta_toronto_official_schedule import _official_csv_url, METADATA_HOST, RESOURCE_ID
from gta_lifecycle_public_review import extend_with_master
from gta_daily_result_archive import desktop_log_diagnostics
import gta_free_dataset_cache as grants

ROOT = Path(__file__).resolve().parents[1]


class DesktopSourceRecoveryTests(unittest.TestCase):
    def test_school_pinned_revision(self):
        sources = json.loads((ROOT / "config/sources.json").read_text(encoding="utf-8"))
        source = next(row for row in sources if row["id"] == "ontario_private_schools")
        resource = {"id": source["resource_id"],
                    "name": source["resource_name_exact"] if "resource_name_exact" in source else source["expected_resource_name"],
                    "format": "CSV",
                    "url": "https://data.ontario.ca/dataset/7a049187-cf29-4ffe-9028-235b95c61fa3/resource/d16de265-35e9-4277-9381-0c311e802e39/download/private_school_contact_information_eng97.csv"}
        self.assertEqual(choose_ckan_resource({"resources": [resource]}, source), resource)
        with self.assertRaises(RuntimeError):
            choose_ckan_resource({"resources": [dict(resource, id="wrong-resource")]}, source)
        with self.assertRaises(RuntimeError):
            choose_ckan_resource({"resources": [dict(resource, url="https://data.ontario.ca/international_private_schools.csv")]}, source)

    def test_toronto_exact_dump_url(self):
        url = "https://" + METADATA_HOST + "/datastore/dump/" + RESOURCE_ID
        self.assertEqual(_official_csv_url(url), url)
        for bad in (url + "?format=json", url + "x", url.replace(METADATA_HOST, "example.org")):
            with self.assertRaises(ValueError):
                _official_csv_url(bad)

    def test_crosswalk_is_identity_only_and_preserves_evidence(self):
        rows = [{"project_id": "LC-001", "name": "Original", "location": "Toronto",
                 "source_urls": ["https://example.org/official"]}]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "master.json"
            data = {"projects": [{"id": "LC-001", "name": "Renamed", "location": "Toronto"},
                                 {"id": "LC-374", "name": "New identity", "location": "Ottawa"}]}
            path.write_text(json.dumps(data), encoding="utf-8")
            combined, coverage = extend_with_master(rows, "FULL_BASELINE", path)
            self.assertEqual(combined[0], rows[0])
            self.assertEqual(combined[1]["project_id"], "LC-374")
            self.assertTrue(combined[1]["identity_only"])
            self.assertFalse(combined[1]["source_urls"])
            self.assertIn("IDENTITY_CROSSWALK", coverage)
            data["projects"].append(data["projects"][-1])
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                extend_with_master(rows, "FULL_BASELINE", path)

    def test_current_master_identity_count(self):
        master = ROOT / "editorial/lifecycle-master-register.json"
        if not master.is_file():
            self.skipTest("Master register not available")
        actual = json.loads(master.read_text(encoding="utf-8-sig"))["projects"]
        rows, _ = extend_with_master([], "IDENTITY_ONLY", master)
        self.assertEqual(len(rows), len(actual))
        self.assertTrue(all(r["identity_only"] for r in rows))

    def test_safe_log_diagnostics_no_raw_secrets_or_old_logs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / "V6_LOGS/municipal_collector.log"
            path.parent.mkdir()
            path.write_text("!! FAILED: URL failed identity check: secret=NEVER_EXPORT", encoding="utf-8")
            started = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)
            result = desktop_log_diagnostics(root, started)
            self.assertEqual(result["V6_LOGS/municipal_collector.log"]["diagnostic_counts"]["SOURCE_IDENTITY_MISMATCH"], 1)
            self.assertNotIn("NEVER_EXPORT", json.dumps(result))
            os.utime(path, (0, 0))
            self.assertEqual(desktop_log_diagnostics(root, started), {})


if __name__ == "__main__":
    unittest.main()
