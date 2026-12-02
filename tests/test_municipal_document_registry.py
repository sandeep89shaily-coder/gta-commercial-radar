import csv
import tempfile
import unittest
from pathlib import Path
from municipal_document_registry import validate, report, ROOT, ALLOWED
from gta_ontario_municipal_document_collector import registry

class RegistryTest(unittest.TestCase):
    def test_all_official_entrypoints_registered_without_false_operational_claims(self):
        records=validate(ROOT/"config"/"municipal_document_sources.csv")
        self.assertTrue({r["city"] for r in records}.issubset(ALLOWED))
        self.assertEqual({r["city"] for r in registry().values()}, ALLOWED)
        self.assertEqual(len(ALLOWED), 51)
        with tempfile.TemporaryDirectory() as t:
            result=report(ROOT/"config"/"municipal_document_sources.csv",t)
            self.assertEqual(result["registered_sources"],len(records))
            self.assertEqual(result["documents_retrieved"],0)
            self.assertEqual(result["automated_source_fetch_approved"],0)
            self.assertEqual(result["commercial_reuse_permissions_confirmed"],0)

    def test_reject_duplicate_and_unverified_claims(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"sources.csv"
            original=(ROOT/"config"/"municipal_document_sources.csv").read_text()
            p.write_text(original.replace("OFFICIAL_INDEX_CONFIRMED_DOCUMENT_FETCH_UNTESTED",
                                           "PRODUCTION_READY"),encoding="utf-8")
            with self.assertRaises(ValueError):
                validate(p)

if __name__=="__main__":
    unittest.main()
