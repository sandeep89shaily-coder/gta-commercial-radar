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

if __name__=="__main__":
    unittest.main()
