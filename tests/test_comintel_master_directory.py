import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "website"))
from build_seo_pages import reconcile_directory

class TestMasterDirectory(unittest.TestCase):
    def test_only_approved_eligible_records_resolve_identity(self):
        tracking = [{"id":"LC-001","name":"Existing","location":"Ontario"},
                    {"id":"LC-002","name":"Pending","location":"Ontario"}]
        projects = [
            {"id":"LC-001","origin":"original_register","public_record_ids":["approved"]},
            {"id":"LC-002","origin":"original_register","public_record_ids":["tender"]},
            {"id":"LC-003","origin":"approved_public_research","public_record_ids":["new"]},
            {"id":"LC-004","origin":"approved_public_research","public_record_ids":["unpublished"]},
        ]
        rows = [
            {"id":"approved","company":"Existing","source_date":"2026-12-08","stage":"Planning"},
            {"id":"new","company":"New","source_date":"2026-12-08","stage":"Planning"},
            {"id":"tender","company":"Pending","source_date":"2026-12-08","stage":"Open tender","bid_deadline":"2027-01-01"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "master.json"
            path.write_text(json.dumps({"schema":1,"projects":projects}), encoding="utf-8")
            pending, links, stats = reconcile_directory(tracking, rows, path)
        self.assertEqual(pending, [tracking[1]])
        self.assertEqual(links, {"approved":"LC-001","new":"LC-003"})
        self.assertEqual(stats, (3, 2))

if __name__ == "__main__":
    unittest.main()
