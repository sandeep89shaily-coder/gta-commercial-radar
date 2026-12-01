import datetime as dt
import unittest
from gta_alberta_grande_prairie_staged import FIELDS, validate_layer, normalize_fixture

class GrandePrairieStagedTests(unittest.TestCase):
    def test_metadata_only(self):
        meta = {"name": "2026 Inspection Permits", "objectIdField": "RecordID",
                "fields": [{"name": k, "type": "esriFieldTypeDate" if k == "DateIssued" else "esriFieldTypeString"} for k in FIELDS]}
        result = validate_layer(meta)
        self.assertEqual(result["records_downloaded"], 0)
        self.assertTrue(result["rights_status"].startswith("HOLD"))
        with self.assertRaises(ValueError):
            validate_layer(dict(meta, name="Other layer"))

    def test_fixture_only_and_no_private_fields(self):
        instant = dt.datetime(2026, 11, 29, 20, tzinfo=dt.timezone.utc)
        row = {"RecordID": 1, "PermitNumber": "TEST-1", "DateIssued": instant.timestamp()*1000,
               "ConstructionType": "Industrial warehouse", "ADDRESS": "Example industrial road"}
        today = dt.date(2026, 11, 30)
        result = normalize_fixture(row, today, time_reference="UTC_INSTANT_TO_ALBERTA")
        self.assertEqual(result["source_date"], "2026-11-29")
        self.assertFalse(result["publication"])
        self.assertEqual(result["procurement_state"], "UNVERIFIED")
        with self.assertRaises(ValueError):
            normalize_fixture(row, today, time_reference="unknown")
        with self.assertRaises(ValueError):
            normalize_fixture(dict(row, CONTRACTOR_NAME="Excluded"), today, time_reference="UTC_INSTANT_TO_ALBERTA")
