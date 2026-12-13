import unittest,csv,tempfile,datetime as dt
from pathlib import Path
import gta_federal_grant_intelligence as g
class GrantTests(unittest.TestCase):
    def setUp(self):
        self.today=dt.date(2026,12,13)
        self.row=dict(ref_number="test-001",amendment_number="0",amendment_date="",recipient_type="F",recipient_province="ON",recipient_legal_name="Example Industrial Ltd",recipient_city="Sudbury",agreement_title_en="Mine equipment modernization",description_en="Install new industrial equipment",agreement_start_date="2026-11-01",agreement_value="1000000.00",owner_org="example")
    def test_candidate(self):
        row=g.candidate(self.row,self.today-dt.timedelta(days=365),self.today)
        self.assertEqual(row["agreement_value_cad"],"1000000.00")
        self.assertFalse(row["project_location_verified"])
        self.assertFalse(row["open_supplier_package_verified"])
    def test_exclude_individuals_and_other_provinces(self):
        for changes in ({"recipient_type":"P"},{"recipient_province":"BC"},{"description_en":"training","agreement_title_en":"training"}):
            self.assertIsNone(g.candidate(dict(self.row,**changes),self.today-dt.timedelta(days=365),self.today))
    def test_amendment_not_new_award(self):
        row=g.candidate(dict(self.row,amendment_number="1",amendment_date="2026-12-01",agreement_start_date="2020-01-01"),self.today-dt.timedelta(days=365),self.today)
        self.assertEqual(row["amendment_number"],"1")
        self.assertEqual(row["agreement_event_date"],"2026-12-01")
    def test_stream_deduplicate_conflicts(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source=root/"grants.csv"
            with source.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=list(self.row))
                w.writeheader();w.writerow(self.row);w.writerow(self.row)
                w.writerow(dict(self.row,ref_number="test-002"))
                w.writerow(dict(self.row,ref_number="test-002",agreement_value="500"))
            result=g.run(source,root/"review",today=self.today)
            self.assertEqual(result["rows_scanned"],4)
            self.assertEqual(result["candidates"],1)
            self.assertEqual(result["status"],"PARTIAL_CONFLICTS_HELD")
if __name__=="__main__":unittest.main()
