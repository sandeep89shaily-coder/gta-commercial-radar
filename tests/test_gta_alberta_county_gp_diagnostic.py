import json
import unittest
from gta_alberta_county_gp_diagnostic import FIELDS, LAYER, validate, probe

class CountyGPDiagnosticTests(unittest.TestCase):
    def metadata(self):
        return {"id":5, "name":"Development Permits",
                "fields":[{"name":k,"type":v} for k,v in FIELDS.items()],
                "advancedQueryCapabilities":{"supportsPagination":True},
                "maxRecordCount":1000}

    def test_count_only(self):
        calls = []
        def download(url, **kwargs):
            calls.append((url, kwargs["params"]))
            return json.dumps(self.metadata() if url == LAYER else {"count":123}).encode()
        report = probe(download=download, robots=lambda *args: None)
        self.assertEqual(report["total_source_rows"],123)
        self.assertEqual(report["records_downloaded"],0)
        self.assertEqual(calls[1][1]["returnCountOnly"],"true")
        self.assertNotIn("outFields", calls[1][1])
        self.assertFalse(report["publication"])

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            validate(dict(self.metadata(),id=6))
        with self.assertRaises(ValueError):
            validate(dict(self.metadata(),fields=[]))

    def test_invalid_count(self):
        def download(url, **kwargs):
            return json.dumps(self.metadata() if url == LAYER else {"error":{"code":403}}).encode()
        with self.assertRaises(ValueError):
            probe(download=download,robots=lambda *args:None)
