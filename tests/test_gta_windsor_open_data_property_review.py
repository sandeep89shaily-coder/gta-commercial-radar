import json
import tempfile
import unittest
from pathlib import Path
from gta_windsor_property_join_diagnostic import probe, LAYER

class WindsorPropertyReviewTests(unittest.TestCase):
    def test_unique_only_review(self):
        rows = [
            dict(record_id="A", property_id_candidate="1", address="", source_url="planning"),
            dict(record_id="B", property_id_candidate="2", address="", source_url="planning"),
            dict(record_id="C", property_id_candidate="3", address="", source_url="planning"),
        ]
        def download(url, **kwargs):
            if url == LAYER:
                return json.dumps(dict(id=1,name="AddressPolygon",fields=[
                    dict(name="PROP_RSN",type="esriFieldTypeInteger"),
                    dict(name="Address",type="esriFieldTypeString")])).encode()
            return json.dumps(dict(features=[dict(attributes=dict(PROP_RSN=i,Address=a))
                        for i,a in [(1,"Example Industrial Road"),(2,"Road A"),(2,"Road B")]])).encode()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            report = probe(rows,download=download,robots=lambda *args:None,output=out)
            review = json.loads((out/"WINDSOR_ADDRESS_REVIEW_ONLY.json").read_text())
            self.assertEqual(report["application_review_rows"],1)
            self.assertEqual(review[0]["record_id"],"A")
            self.assertEqual(review[0]["source_publication_date"],"")
            self.assertNotIn("address",review[0])
            self.assertFalse(review[0]["publication"])
            self.assertEqual(rows[0]["address"],"")
