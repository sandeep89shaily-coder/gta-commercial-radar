import json
import unittest
from gta_alberta_airdrie_diagnostic import probe,FIELDS,LAYER

class AirdrieDiagnosticTests(unittest.TestCase):
    def test_counts_only(self):
        meta=dict(id=0,name="Airdrie_BuildingAndTradePermits",
                  fields=[dict(name=k,type=v) for k,v in FIELDS.items()])
        def download(url,**kwargs):
            if url==LAYER: return json.dumps(meta).encode()
            self.assertEqual(kwargs["params"]["returnCountOnly"],"true")
            return b'{"count":42}'
        self.assertEqual(probe(download,lambda *args:None)["total_source_rows"],42)
        meta["fields"]=[]
        with self.assertRaises(ValueError): probe(download,lambda *args:None)
    def test_access_gate(self):
        def denied(*args): raise ValueError("HTTP_403")
        def download(*args,**kwargs): self.fail("Network query after access denial")
        with self.assertRaisesRegex(ValueError,"403"): probe(download,denied)
