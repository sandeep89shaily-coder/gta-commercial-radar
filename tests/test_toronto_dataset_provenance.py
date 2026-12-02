import csv
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from gta_freshness_first_daily_selection import run, GENERAL_ALL, TORONTO_ACTIVE_DATASET

class TorontoProvenanceTest(unittest.TestCase):
    def test_dataset_is_not_record_verification(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            row=dict(city="Toronto",address="20 BAY ST",project_id="toronto_active_building_permits:26 276061",
                source_id="toronto_active_building_permits",source_keys="26 276061 BLD|00",
                description="Commercial office interior alterations and renovation of existing space",
                observation="UNCHANGED",first_seen_local="2026-11-30",last_seen_local="2026-12-01",
                source_record_date="2026-11-27",current_source_status="Application Acceptable",
                record_source_url="")
            with (root/"GTA_RADAR_DAILY_PUBLIC_RECORDS.csv").open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=list(row));w.writeheader();w.writerow(row)
            result=run(root,today="2026-12-01")
            with (root/GENERAL_ALL).open(encoding="utf-8-sig") as f:
                item=next(csv.DictReader(f))
            self.assertEqual(item["source_url"],TORONTO_ACTIVE_DATASET)
            self.assertEqual(item["source_url_basis"],"OFFICIAL_DATASET_REFERENCE_NOT_EXACT_PERMIT_PROOF")
            self.assertEqual(item["source_record_keys"],row["source_keys"])
            self.assertEqual(item["exact_project_source_verified"],"False")
            self.assertEqual(result["counts"]["toronto_dataset_provenance_recovered"],1)
