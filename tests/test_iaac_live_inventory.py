import json,tempfile,unittest
from pathlib import Path
import gta_iaac_live_inventory as m

class InventoryTests(unittest.TestCase):
    def fixture(self,fail_layer=None):
        def fetch(url,params):
            layer=int(url.split("/")[-2] if url.endswith("/query") else url.split("/")[-1])
            if layer==fail_layer:raise OSError("offline")
            if not url.endswith("/query"):
                return {"name":m.LAYERS[layer],"maxRecordCount":1,"fields":[{"name":"OBJECTID","type":"esriFieldTypeOID"}]+[{"name":n,"type":"esriFieldTypeString"} for n in sorted(m.REQUIRED|{"location_en"})]}
            ids=[1,2,3] if layer==1 else []
            if params.get("returnIdsOnly"):return {"objectIds":ids}
            if params.get("returnCountOnly"):return {"count":len(ids)}
            i=int(params["objectIds"])
            return {"features":[{"attributes":{"OBJECTID":i,"project_id":"123" if i<3 else "456","project_name_en":"Sample plant","province_codes":"ON" if i<3 else "AB","project_state_en":"In progress","location_en":"Site "+str(i)}}]}
        return fetch
    def test_complete_snapshot_and_locations(self):
        with tempfile.TemporaryDirectory() as folder:
            r=m.run(folder,fetch=self.fixture(),day="2026-12-13")
            self.assertEqual(r["status"],"ALL_LAYERS_REVIEW_READY")
            self.assertEqual(r["unique_ontario_project_ids"],1)
            self.assertEqual(r["layers"]["1"]["enumerated_records"],3)
            p=Path(folder)/"GTA_RADAR_IAAC_LIVE_CHANGES.json"
            self.assertEqual(len(json.loads(p.read_text())["changes"][0]["records"]),2)
            self.assertEqual(m.run(folder,fetch=self.fixture(),day="2026-12-14")["changed_project_ids"],0)
    def test_partial_preserves_baseline(self):
        with tempfile.TemporaryDirectory() as folder:
            m.run(folder,fetch=self.fixture(),day="2026-12-13")
            p=Path(folder)/"GTA_RADAR_IAAC_LIVE_BASELINE.json"
            old=p.read_bytes()
            r=m.run(folder,fetch=self.fixture(2),day="2026-12-14")
            self.assertFalse(r["baseline_replaced"])
            self.assertEqual(p.read_bytes(),old)
    def test_truncated_rejected(self):
        normal=self.fixture()
        def fetch(url,params):
            if "objectIds" in params:return {"features":[],"exceededTransferLimit":True}
            return normal(url,params)
        with self.assertRaises(ValueError):m.collect_layer(1,fetch)
    def test_unapproved_host(self):
        self.assertFalse(m.allowed("https://example.org/MapServer/1"))
        self.assertFalse(m.allowed(m.BASE+"/3"))
        self.assertTrue(m.allowed(m.BASE+"/1/query"))
if __name__=="__main__":unittest.main()
