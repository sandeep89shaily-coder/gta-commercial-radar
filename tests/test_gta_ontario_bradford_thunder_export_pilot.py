import csv
import tempfile
import unittest
from pathlib import Path
from gta_ontario_bradford_thunder_export_pilot import parse, THUNDER

class ExportTests(unittest.TestCase):
    def test_both_cities(self):
        for city in ("Thunder Bay","Bradford West Gwillimbury"):
            with self.subTest(city=city), tempfile.TemporaryDirectory() as d:
                p=Path(d)/"fixture.csv"
                row={v:"" for v in THUNDER.values()}
                row.update(PERMIT_NUMBER="P-1",PROPERTYLOCATION="10 Industrial Road",
                    FOLDERDESCRIPTION="Warehouse expansion",WORKDESC="Commercial",
                    STATUSDESC="Active",CONSTRUCTION_VALUE="1200000",INDATE="2026-11-27")
                with p.open("w",newline="",encoding="utf-8") as f:
                    w=csv.DictWriter(f,fieldnames=list(row))
                    w.writeheader()
                    w.writerows([row,row,dict(row,PERMIT_NUMBER="P-2",FOLDERDESCRIPTION="Single detached house"),
                      dict(row,PERMIT_NUMBER="P-3",STATUSDESC="Withdrawn"),
                      dict(row,PERMIT_NUMBER="P-4"),dict(row,PERMIT_NUMBER="P-4",PROPERTYLOCATION="Different site")])
                result=parse(city,p,THUNDER)
                self.assertEqual(result["source_rows"],6)
                self.assertEqual(result["conflicting_ids"],1)
                self.assertEqual(len(result["records"]),1)
                self.assertEqual(result["records"][0]["record_id"],"P-1")
                self.assertEqual(result["records"][0]["source_publication_date"],"")
                self.assertFalse(result["publication"])
                self.assertFalse(result["live_collection"])
    def test_bad_mapping(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.csv"
            p.write_text("id,address\n1,Main Street\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                parse("Bradford West Gwillimbury",p,{"id":"id"})
            with self.assertRaises(ValueError):
                parse("Thunder Bay",p,THUNDER)
if __name__=="__main__":
    unittest.main()
