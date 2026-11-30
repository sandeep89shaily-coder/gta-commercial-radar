import unittest
from gta_windsor_open_data_pilot import research, day

class WindsorResearchTests(unittest.TestCase):
    def test_address_join_requires_same_folder_and_date(self):
        row = dict(OBJECTID=1,parent_folder_id="0012",application_number="TEST-1",
                   application_description="Industrial warehouse",application_type="Site Plan",
                   meeting_date="2026-11-26",committee_decision="Pending")
        addr = dict(OBJECTID=2,parent_folder_id=12,primary_address="Example Industrial Road",meeting_date="2026-11-26")
        result = research([row],[addr])
        self.assertEqual(result[0]["address"],"Example Industrial Road")
        self.assertEqual(result[0]["source_publication_date"],"")
        self.assertFalse(result[0]["publication"])
        self.assertEqual(research([row],[dict(addr,meeting_date="2026-11-25")])[0]["address"],"")
        self.assertEqual(research([row],[addr,dict(addr,primary_address="Other location")])[0]["address"],"")
        self.assertEqual(research([row,dict(row,OBJECTID=4,application_description="Different warehouse")],[addr]),[])
        self.assertEqual(research([dict(row,application_description="Single detached house")],[addr]),[])
