import json,tempfile,unittest
from pathlib import Path
import gta_iaac_live_inventory as m
class DiagnosticsTests(unittest.TestCase):
    def test_metadata_retained_when_schema_rejected(self):
        def fetch(url,params):
            if params:raise AssertionError("Should hold before querying")
            layer=int(url.rsplit("/",1)[-1])
            return {"name":m.LAYERS[layer],"fields":[{"name":"OBJECTID","type":"esriFieldTypeOID"}]}
        with tempfile.TemporaryDirectory() as folder:
            result=m.run(folder,fetch=fetch)
            self.assertFalse(result["baseline_replaced"])
            for layer in m.LAYERS:
                self.assertIn("missing:",result["layers"][str(layer)]["error_message"])
                obj=json.loads((Path(folder)/("IAAC_LAYER_"+str(layer)+"_METADATA.json")).read_text())
                self.assertEqual(obj["name"],m.LAYERS[layer])
if __name__=="__main__":unittest.main()
