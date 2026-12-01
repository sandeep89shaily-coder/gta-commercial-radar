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
    def test_oxford_shared_export_isolates_municipalities(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"county.csv"
            p.write_text("id,city,address,description,category,status,private_contact\n"
                         "S-1,Woodstock,10 Example Rd,Warehouse expansion,Industrial,Active,PRIVATE\n"
                         "S-1,Ingersoll,20 Example Rd,Factory expansion,Industrial,Active,PRIVATE\n"
                         "S-1,Tillsonburg,30 Example Rd,Warehouse expansion,Industrial,Active,PRIVATE\n"
                         "S-2,Norwich,40 Example Rd,Warehouse expansion,Industrial,Active,PRIVATE\n"
                         "S-3,,50 Example Rd,Warehouse expansion,Industrial,Active,PRIVATE\n",encoding="utf-8")
            mapping={"id":"id","municipality":"city","address":"address","description":"description","category":"category","status":"status"}
            for city in ("Woodstock","Ingersoll","Tillsonburg"):
                result=parse(city,p,mapping)
                self.assertEqual(result["source_rows"],5)
                self.assertEqual(result["municipality_rows"],1)
                self.assertEqual(result["conflicting_ids"],0)
                self.assertEqual(len(result["records"]),1)
                self.assertEqual(result["records"][0]["city"],city)
                self.assertNotIn("PRIVATE",str(result))
                self.assertFalse(result["publication"])
                self.assertFalse(result["live_collection"])
            with self.assertRaises(ValueError):
                parse("Woodstock",p,{k:v for k,v in mapping.items() if k!="municipality"})
    def test_innisfil_report_identity_and_issue_month(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.csv"
            header="Permit #,Address,Title,Proposed Use,Status *,Date Issued,Construction Value\n"
            p.write_text(header+"2025-1234,10 Example Rd,New school,Institutional,Issued,2026-10-19,500000\n"
                         "2026-1235,20 Example Rd,Office renovation,Commercial,Occupancy,2026-10-03,10000\n"
                         "2026-1236,30 Example Rd,New house,Residential,Issued,2026-10-03,10000\n",encoding="utf-8")
            mapping={"id":"Permit #","address":"Address","description":"Title","category":"Proposed Use","status":"Status *","issue_date":"Date Issued","value":"Construction Value"}
            url="https://eservices.innisfil.ca/BuildingIssuedReports/GetReport/10/2026"
            today=dt.date(2026,12,1)
            result=parse("Innisfil",p,mapping,source_url=url,today=today)
            self.assertEqual(result["source_rows"],3)
            self.assertEqual(len(result["records"]),1)
            row=result["records"][0]
            self.assertEqual(row["record_id"],"2025-1234")
            self.assertEqual(row["source_url"],url)
            self.assertEqual(row["date_basis"],"PERMIT_ISSUE_DATE_NOT_PUBLICATION")
            self.assertEqual(row["source_publication_date"],"")
            self.assertFalse(row["publication"])
            self.assertFalse(result["live_collection"])
            for bad in (None,url.replace("innisfil.ca","example.ca"),url.replace("/10/","/9/")):
                with self.assertRaises(ValueError):
                    parse("Innisfil",p,mapping,source_url=bad,today=today)
if __name__=="__main__":
    unittest.main()
