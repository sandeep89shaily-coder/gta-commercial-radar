import datetime as dt
import unittest
from gta_ontario_niagara_register_pilot import parse

class NiagaraTests(unittest.TestCase):
    def test_fort_erie(self):
        text="Nov 30, 2026 Zoning Amendment - 3188 YOUNG AVENUE"
        rows=parse("Fort Erie",text+"\n"+text,dt.date(2026,11,30))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["identity_state"],"PROVISIONAL_INDEX_KEY")
        self.assertEqual(rows[0]["source_publication_date"],"")
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(parse("Fort Erie",text,dt.date(2026,11,29)),[])
    def test_fort_erie_linked_rendering(self):
        plain="Nov 30, 2026 Zoning Amendment - 3188 YOUNG AVENUE"
        url="https://www2.forterie.ca/resource/eservicesPlanning.xsp?s1=PZAA-MOPY-DTMM6P"
        linked="Nov 30, 2026 [Zoning Amendment - 3188 YOUNG AVENUE]("+url+")"
        rows=parse("Fort Erie",plain+"\n"+linked,dt.date(2026,12,1))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["source_url"],url)
        rows=parse("Fort Erie",linked.replace("www2.forterie.ca","example.org"),dt.date(2026,12,1))
        self.assertNotIn("example.org",rows[0]["source_url"])
    def test_port_colborne_heading_without_file_no(self):
        rows=parse("Port Colborne","5088 Highway 140 (Asahi Kasei Lands) - D14-06-25",dt.date(2026,12,1))
        self.assertEqual(rows[0]["application_ids"],["D14-06-25"])
        self.assertEqual(rows[0]["project_or_location_label"],"5088 Highway 140 (Asahi Kasei Lands)")
        self.assertEqual(rows[0]["address"],"5088 Highway 140")
        self.assertFalse(rows[0]["publication"])
    def test_port_colborne(self):
        text="VL Forkes Road - File No. D14-04-26 / D11-02-26"
        rows=parse("Port Colborne",text,dt.date(2026,11,30))
        self.assertEqual(rows[0]["application_ids"],["D11-02-26","D14-04-26"])
        self.assertEqual(rows[0]["source_event_date"],"")
        self.assertFalse(rows[0]["commercial_candidate"])
        self.assertEqual(parse("Port Colborne",text+"\n"+text.replace("Forkes","Other"),dt.date(2026,11,30)),[])
if __name__=="__main__":
    unittest.main()
