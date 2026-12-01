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
    def test_port_colborne(self):
        text="VL Forkes Road - File No. D14-04-26 / D11-02-26"
        rows=parse("Port Colborne",text,dt.date(2026,11,30))
        self.assertEqual(rows[0]["application_ids"],["D11-02-26","D14-04-26"])
        self.assertEqual(rows[0]["source_event_date"],"")
        self.assertFalse(rows[0]["commercial_candidate"])
        self.assertEqual(parse("Port Colborne",text+"\n"+text.replace("Forkes","Other"),dt.date(2026,11,30)),[])
if __name__=="__main__":
    unittest.main()
