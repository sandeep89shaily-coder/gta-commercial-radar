import json
import unittest
from gta_ontario_ottawa_kingston_pilot import fetch, research

class OttawaKingstonTests(unittest.TestCase):
    def test_permission_gate(self):
        with self.assertRaisesRegex(ValueError,"confirmation required"):
            fetch("Ottawa",download=lambda *a,**k:self.fail("network called"))

    def test_kingston_duplicate_conflict_and_residential(self):
        base=dict(RECORD_ID="SP-1",ADDR_FULL="10 Industrial Road",RECORD_TYPE="Site Plan",
                  RECORD_STATUS="Active",DESCRIPTION="Warehouse expansion",PUBLIC_MEETING_DATE=None)
        rows,conflicts=research("Kingston",[base,dict(base)])
        self.assertEqual(len(rows),1)
        self.assertEqual(conflicts,0)
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(rows[0]["source_publication_date"],"")
        rows,conflicts=research("Kingston",[base,dict(base,ADDR_FULL="20 Industrial Road")])
        self.assertEqual((len(rows),conflicts),(0,1))
        self.assertEqual(research("Kingston",[dict(base,DESCRIPTION="Single detached house")])[0],[])

    def test_ottawa_classification_only(self):
        row=dict(APPLICATION_NUMBER="A-1",ADDRESS_NUMBER_ROAD_NAME="1 Industrial Road",
                 APPLICATION_TYPE_EN="Industrial development",OBJECT_CURRENT_STATUS_EN="Active",
                 APPLICATION_DATE=1000,OBJECT_CURRENT_STATUS_DATE=2000)
        records,_=research("Ottawa",[row])
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]["description"],"")
        self.assertEqual(records[0]["raw_source_dates"]["APPLICATION_DATE"],1000)
        self.assertEqual(records[0]["source_publication_date"],"")

    def test_generic_ottawa_application_retained_without_commercial_claim(self):
        row=dict(APPLICATION_NUMBER="A-2",ADDRESS_NUMBER_ROAD_NAME="10 Example Road",
                 APPLICATION_TYPE_EN="Site Plan Control",OBJECT_CURRENT_STATUS_EN="Active",
                 APPLICATION_DATE=1000,OBJECT_CURRENT_STATUS_DATE=2000)
        records, conflicts=research("Ottawa",[row])
        self.assertEqual((len(records), conflicts),(1,0))
        self.assertFalse(records[0]["commercial_candidate"])
        self.assertTrue(records[0]["scope_verification_required"])
        self.assertFalse(records[0]["publication"])
        self.assertEqual(research("Ottawa",[dict(row,OBJECT_CURRENT_STATUS_EN="Withdrawn")])[0],[])

    def test_ottawa_multi_parcel_retained(self):
        row=dict(APPLICATION_NUMBER="A-3",ADDRESS_NUMBER_ROAD_NAME="1 Industrial Road",
                 APPLICATION_TYPE_EN="Site Plan Control",OBJECT_CURRENT_STATUS_EN="Active",
                 APPLICATION_DATE=1000,OBJECT_CURRENT_STATUS_DATE=2000)
        rows, conflicts=research("Ottawa",[row,dict(row,ADDRESS_NUMBER_ROAD_NAME="2 Industrial Road")])
        self.assertEqual((len(rows),conflicts),(1,0))
        self.assertEqual(rows[0]["parcel_addresses"],["1 Industrial Road","2 Industrial Road"])
        self.assertFalse(rows[0]["commercial_candidate"])
        self.assertIn("Open Government Licence",rows[0]["attribution"])

    def test_pagination(self):
        row=dict(OBJECTID=1,APPLICATION_NUMBER="A-1",ADDRESS_NUMBER_ROAD_NAME="1 Industrial Road",
                 APPLICATION_TYPE_EN="Industrial",OBJECT_CURRENT_STATUS_EN="Active",
                 APPLICATION_DATE=1000,OBJECT_CURRENT_STATUS_DATE=2000)
        def download(url,params):
            if not url.endswith("/query"):
                result=dict(objectIdField="OBJECTID",maxRecordCount=1,
                    fields=[dict(name=k,type="esriFieldTypeOID" if k=="OBJECTID" else "esriFieldTypeString") for k in row],
                    advancedQueryCapabilities={"supportsPagination":True})
            elif params.get("returnCountOnly"):
                result={"count":2}
            else:
                result={"features":[{"attributes":dict(row,OBJECTID=params["resultOffset"]+1)}]}
            return json.dumps(result)
        self.assertEqual(len(fetch("Ottawa",authorized=True,download=download,robots=lambda *a:None)),2)


class KingstonPermitTests(unittest.TestCase):
    def test_separate_permit_identity_dates_and_privacy(self):
        row=dict(PERMIT_NUMBER="BP-26-123",ADDRESS="10 Example Road",
                 USE_TYPE="Industrial",STATUS="Active",PROJECTDESCRIPTION="Warehouse expansion",
                 DATE_APPLICATION=1000,DATE_ISSUE=2000,TYPE_OF_WORK="Addition",TOTALVALUATION="1000000",
                 INSPECTOR="Excluded inspector")
        rows,conflicts=research("Kingston permits",[row,dict(row)])
        self.assertEqual((len(rows),conflicts),(1,0))
        self.assertEqual(rows[0]["city"],"Kingston")
        self.assertEqual(rows[0]["source_lane"],"Kingston permits")
        self.assertEqual(rows[0]["identity_state"],"BUILDING_PERMIT_NUMBER")
        self.assertEqual(rows[0]["record_id"],"BP-26-123")
        self.assertEqual(rows[0]["raw_source_dates"]["DATE_ISSUE"],2000)
        self.assertEqual(rows[0]["source_publication_date"],"")
        self.assertFalse(rows[0]["publication"])
        self.assertNotIn("Excluded inspector",str(rows))
        self.assertEqual(research("Kingston permits",[dict(row,STATUS="Completed")])[0],[])
    def test_permit_permission_gate(self):
        with self.assertRaisesRegex(ValueError,"confirmation required"):
            fetch("Kingston permits",download=lambda *a,**k:self.fail("network called"))

class WellandTests(unittest.TestCase):
    def test_welland_parcel_identity_and_no_publication(self):
        row=dict(OBJECTID=17,CivicAddr="10 Example Road",MajorUse="Industrial",
                 Status="Active",IntendUse="Warehouse expansion",DateRecd=1000,ConstType="Addition",
                 CommonName="Not retained")
        rows,conflicts=research("Welland",[row,dict(row)])
        self.assertEqual((len(rows),conflicts),(1,0))
        self.assertEqual(rows[0]["record_id"],"17")
        self.assertEqual(rows[0]["identity_state"],"PARCEL_ROW_ID_NOT_APPLICATION_ID")
        self.assertEqual(rows[0]["raw_source_dates"]["DateRecd"],1000)
        self.assertTrue(rows[0]["commercial_candidate"])
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(rows[0]["source_publication_date"],"")
        self.assertNotIn("Not retained",str(rows))
        self.assertEqual(research("Welland",[dict(row,Status="Withdrawn")])[0],[])

class BellevilleTests(unittest.TestCase):
    def test_belleville_mapping(self):
        row=dict(Application_Number="A-26-1", Location="10 Industrial Road",
                 Application_Type="Site Plan", Application_Status="Active",
                 Proposal="Warehouse expansion", Date_Received=1000,
                 Deemed_Complete_Date=2000, Public_Meeting_Date=None,
                 Council_Date=None, Notice_of_Decision=None,
                 File_Number="F-1", Common_File_Number="C-1",
                 Project_Number="P-1", Gross_Floor_Area_SQ__M_="10000")
        rows, conflicts=research("Belleville",[row,dict(row)])
        self.assertEqual((len(rows),conflicts),(1,0))
        self.assertEqual(rows[0]["source_reference_fields"]["Project_Number"],"P-1")
        self.assertEqual(rows[0]["raw_source_dates"]["Date_Received"],1000)
        self.assertEqual(rows[0]["source_publication_date"],"")
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(rows[0]["rights_state"],"DATASET_SPECIFIC_REUSE_UNVERIFIED")
        rows, conflicts=research("Belleville",[row,dict(row,Project_Number="P-2")])
        self.assertEqual((len(rows),conflicts),(0,1))
    def test_belleville_permission_gate(self):
        with self.assertRaisesRegex(ValueError,"confirmation required"):
            fetch("Belleville",download=lambda *a,**k:self.fail("network called"))

if __name__=="__main__":
    unittest.main()
