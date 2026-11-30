import unittest
from gta_ontario_ministry_planning_diagnostic import inspect

class OntarioMinistryDiagnosticTests(unittest.TestCase):
    def test_counts_only(self):
        raw = b"Case Number,Case Type,Municipality,Received Date,Decision Date,Municipal Address\n1,Plan,City of London,2026-11-28,,Example Road\n2,Plan,Chatham-Kent,,,\n3,Plan,Other London,2026-11-28,,\n"
        result = inspect(raw)
        self.assertEqual(result["rows"],3)
        self.assertEqual(result["target_municipality_exact_label_counts"]["london"],1)
        self.assertEqual(result["target_municipality_exact_label_counts"]["chatham kent"],1)
        self.assertEqual(result["target_received_date_populated"]["chatham kent"],0)
        self.assertEqual(result["project_records_retained"],0)
        self.assertFalse(result["publication"])
    def test_schema_drift(self):
        with self.assertRaises(ValueError):
            inspect(b"Case Number,Address\n1,Test\n")

    def test_legacy_encoding(self):
        raw = "Case Number,Case Type,Municipality,Received Date,Decision Date,Municipal Address\n1,Plan,City of London,2026-11-28,,Example\xa0Road\n".encode("cp1252")
        result = inspect(raw)
        self.assertEqual(result["encoding"], "cp1252_unconfirmed")
        self.assertEqual(result["target_municipality_exact_label_counts"]["london"], 1)
        self.assertEqual(result["project_records_retained"], 0)
