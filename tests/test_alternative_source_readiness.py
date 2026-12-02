import csv
import json
import tempfile
import time
import unittest
from pathlib import Path
from gta_24_city_source_readiness import _sources

class AlternativeReadinessTest(unittest.TestCase):
    def test_live_exact_ids_not_metadata_count(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            start=time.time()-5
            (root/"GTA_RADAR_ALTERNATIVE_OFFICIAL_STATUS.json").write_text(json.dumps(
                {"cities":{"Caledon":{"status":"LIVE_EXACT_IDS_PARTIAL","valid_application_rows":5},
                           "Kitchener":{"status":"BLOCKED_OR_FAILED","valid_application_rows":8}}}))
            with (root/"GTA_RADAR_ALTERNATIVE_OFFICIAL_APPLICATIONS.csv").open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=["city","application_id"]);w.writeheader()
                w.writerows([{"city":"Caledon","application_id":"SPA-2024-0087"},
                             {"city":"Caledon","application_id":"SPA-2024-0087"},
                             {"city":"Caledon","application_id":""},
                             {"city":"Kitchener","application_id":"SP-123"}])
            result=_sources(root,not_before=start)
            cal=next(x for x in result["Caledon"] if x["source"]=="ALTERNATIVE_OFFICIAL")
            kit=next(x for x in result["Kitchener"] if x["source"]=="ALTERNATIVE_OFFICIAL")
            self.assertEqual(cal["application_id_rows"],1)
            self.assertEqual(kit["application_id_rows"],0)
            self.assertTrue(kit["failed"])
