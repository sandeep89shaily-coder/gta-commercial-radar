import unittest
from gta_london_vacant_land_pilot import research, prioritize

class LondonLandInventoryTests(unittest.TestCase):
    def test_inventory_only(self):
        row=dict(OBJECTID=1,Category="10. Site Plans",PlanningDistrict="Airport",
                 GeneralLandUse="Industrial",Status="Vacant Construction Pending",
                 SubdivisionFileNumber="",SitePlanFileNumber="SP-TEST",Hectares=2,
                 ICI_VLI="Yes",LastEditDate=1795900000000)
        result=research([row,dict(row,OBJECTID=2,GeneralLandUse="Residential"),
                         dict(row,OBJECTID=3,Status="Built")])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["site_plan_file_reference"],"SP-TEST")
        self.assertTrue(result[0]["construction_pending_signal"])
        self.assertEqual(result[0]["source_publication_date"],"")
        self.assertFalse(result[0]["publication"])

    def test_priority_order(self):
        base=dict(planning_district="Airport",site_plan_file_reference="",subdivision_file_reference="",
                  construction_pending_signal=False,publication=False)
        rows=[dict(base,inventory_feature_id=1),dict(base,inventory_feature_id=2,site_plan_file_reference="SP-TEST"),
              dict(base,inventory_feature_id=3,construction_pending_signal=True)]
        self.assertEqual([r["inventory_feature_id"] for r in prioritize(rows)],[3,2])
