import datetime as dt
import unittest
from gta_ontario_oxford_index_pilot import parse

class OxfordTests(unittest.TestCase):
    def test_multi_id_and_privacy(self):
        text="### OP 26-18-6 and ZN 6-26-07 - Example Corporation\nIngersoll\nPosted on 11/27/2026"
        rows,status=parse(text,dt.date(2026,11,30))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["application_ids"],["OP26-18-6","ZN6-26-07"])
        self.assertNotIn("Example Corporation",str(rows))
        self.assertFalse(rows[0]["publication"])
    def test_detail_link_and_plain_snapshot_dedup(self):
        path="/services-for-you/planning-and-development/development/applications/detail/op-26-18-6-and-zn-6-26-07-erth-corporation/"
        linked="### [OP 26-18-6 and ZN 6-26-07 - Example]("+path+")\nIngersoll\nPosted on 11/27/2026"
        plain="OP 26-18-6 and ZN 6-26-07 - Example\nIngersoll\nPosted on 11/27/2026"
        rows,status=parse(linked+"\n"+plain,dt.date(2026,12,1))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["detail_url"],"https://www.oxfordcounty.ca"+path)
        self.assertFalse(rows[0]["commercial_candidate"])
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(status["conflicting_groups"],0)
        rows,_=parse(linked.replace(path,"https://example.org/"+path),dt.date(2026,12,1))
        self.assertEqual(rows[0]["detail_url"],"")
    def test_wrong_city_and_future(self):
        text="ZN 8-26-23 - Example\nIngersoll\nPosted on 11/19/2026\nZN 7-26-07 - Example\nTillsonburg\nPosted on 12/01/2026"
        rows,status=parse(text,dt.date(2026,11,30))
        self.assertEqual(rows,[])
        self.assertEqual(status["rejected"],2)
    def test_duplicate_and_conflicting_dates(self):
        line="ZN 8-26-23 - Example\nWoodstock\nPosted on 11/19/2026"
        today=dt.date(2026,11,30)
        self.assertEqual(len(parse(line+"\n"+line,today)[0]),1)
        rows,status=parse(line+"\n"+line.replace("11/19","11/20"),today)
        self.assertEqual(rows,[])
        self.assertEqual(status["conflicting_groups"],1)
if __name__=="__main__":
    unittest.main()
