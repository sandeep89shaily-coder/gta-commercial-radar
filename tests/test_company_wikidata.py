import datetime as dt
import tempfile
import unittest
from pathlib import Path
from gta_company_wikidata import refresh

def item(label,qid,url):
    return {"label":{"value":label},"item":{"value":"http://www.wikidata.org/entity/"+qid},"website":{"value":url}}

class WikidataTests(unittest.TestCase):
    def test_exact_public_allowlist_cache_and_ambiguous_results(self):
        report={"organizations":[{"name":n} for n in ["Example Ltd","Other Ltd","Not approved"]]}
        calls=[]
        def fake(names):
            calls.append(names)
            return [item("Example Ltd","Q1","https://example.com/"),
                    item("Other Ltd","Q2","https://other.example/"),
                    item("Other Ltd","Q3","https://other2.example/"),
                    item("Not approved","Q4","https://no.example/")]
        with tempfile.TemporaryDirectory() as d:
            rows,s=refresh(report,["Example Ltd","Other Ltd"],Path(d),fetch=fake)
            self.assertEqual(len(rows),1)
            self.assertEqual(s["ambiguous_names"],1)
            self.assertEqual(s["newly_checked"],2)
            self.assertEqual(s["approved_sources"],0)
            self.assertEqual(calls,[["Example Ltd","Other Ltd"]])
            _,s=refresh(report,["Example Ltd","Other Ltd"],Path(d),fetch=fake,max_batches=0)
            self.assertEqual(s["cached_checked"],2)
            self.assertEqual(len(calls),1)
    def test_provider_error_does_not_mark_checked(self):
        def fail(names):
            raise OSError("Unavailable")
        with tempfile.TemporaryDirectory() as d:
            _,s=refresh({"organizations":[{"name":"Example Ltd"}]},["Example Ltd"],Path(d),fetch=fail)
            self.assertEqual(s["pending"],1)
            self.assertEqual(s["provider_error"],"OSError")
            self.assertEqual(s["newly_checked"],0)

if __name__=="__main__":
    unittest.main()
