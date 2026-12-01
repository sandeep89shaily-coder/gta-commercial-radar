import json
import unittest
from gta_windsor_open_data_diagnostic import BASE, LAYERS, probe

class WindsorOpenDataTests(unittest.TestCase):
    def test_counts_only(self):
        calls = []
        def download(url, **kwargs):
            calls.append((url, kwargs["params"]))
            if url.endswith("/query"):
                return b'{"count":42}'
            ident = int(url.rsplit("/",1)[1])
            name, fields = LAYERS[ident]
            return json.dumps(dict(id=ident,name=name,fields=[{"name":f,"type":"esriFieldTypeString"} for f in fields])).encode()
        result = probe(download=download,robots=lambda *args:None)
        self.assertEqual(len(result),2)
        self.assertTrue(all(x["rows"]==42 and x["records_downloaded"]==0 for x in result))
        self.assertTrue(all(x["join_status"]=="NOT_VERIFIED" for x in result))
        for url,params in calls:
            if url.endswith("/query"):
                self.assertEqual(params["returnCountOnly"],"true")
                self.assertNotIn("outFields",params)

    def test_schema_mismatch(self):
        with self.assertRaises(ValueError):
            probe(download=lambda *a,**kw:b'{"id":16,"name":"wrong","fields":[]}', robots=lambda *args:None)
