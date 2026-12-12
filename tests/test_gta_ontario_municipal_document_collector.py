import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from gta_ontario_municipal_document_collector import CITIES, registry, candidates, run, allowed_document

class MunicipalDocumentCollectorTests(unittest.TestCase):
    def setUp(self):
        self.index=registry()["orillia_documents"]["url"]
        self.doc="https://orillia.civicweb.net/document/123"
        self.ap={"orillia_documents":{"index_url":self.index,
            "automated_index_allowed":True,"rights_evidence":"fixture only",
            "automated_document_allowed":True,"internal_research_reuse_allowed":True,
            "document_urls":[self.doc]}}
        self.html=('<a href="'+self.doc+'">Planning agenda</a>').encode()
        self.raw=b"%PDF-1.4 fixture"
        self.calls=[]
        self.extractions=[]
    def fetch(self,url,limit):
        self.calls.append(url)
        if url==self.index:return self.html,"text/html"
        if url==self.doc:return self.raw,"application/pdf"
        raise AssertionError("unexpected URL")
    def extract(self,data):
        self.extractions.append(data)
        return [{"page":1,"text":"Industrial site plan","text_present":True},
                {"page":2,"text":"","text_present":False}]
    def test_roster(self):
        self.assertEqual(len(CITIES),51)
        self.assertEqual(len(set(CITIES)),51)
        self.assertEqual({row["city"] for row in registry().values()},set(CITIES))
        self.assertIn("Ottawa",CITIES)
        self.assertIn("Toronto",CITIES)
    def test_no_approval_no_network(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(d,{},fetcher=self.fetch)
            self.assertEqual(self.calls,[])
            self.assertEqual(len(r["municipalities"]),51)
            self.assertEqual(r["verified_projects"],0)
            work=json.loads((Path(d)/"DOCUMENT_PERMISSION_WORKLIST.json").read_text())
            self.assertEqual(len(work),r["registered_sources"])
            self.assertTrue(all(not row["publication"] for row in work))
    def test_discovery_is_not_document_permission(self):
        with tempfile.TemporaryDirectory() as d:
            self.ap["orillia_documents"]["automated_document_allowed"]=False
            r=run(d,self.ap,fetcher=self.fetch)
            self.assertEqual(self.calls,[self.index])
            self.assertEqual(r["new_or_changed_documents"],0)
    def test_revision_and_ocr_pending(self):
        with tempfile.TemporaryDirectory() as d:
            one=run(d,self.ap,fetcher=self.fetch,extractor=self.extract)
            self.assertEqual(one["new_or_changed_documents"],1)
            row=json.loads((Path(d)/"DOCUMENT_REVIEW_QUEUE.json").read_text())[0]
            self.assertEqual(row["ocr_pending_pages"],[2])
            self.assertIsNone(row["publication_date"])
            self.assertFalse(row["publication"])
            two=run(d,self.ap,fetcher=self.fetch,extractor=self.extract)
            self.assertEqual(two["new_or_changed_documents"],0)
            self.assertEqual(len(self.extractions),1)
            self.raw+=b" revised"
            three=run(d,self.ap,fetcher=self.fetch,extractor=self.extract)
            self.assertEqual(three["new_or_changed_documents"],1)
            row=json.loads((Path(d)/"DOCUMENT_REVIEW_QUEUE.json").read_text())[0]
            self.assertEqual(row["observation"],"REVISION")
            self.assertTrue(row["previous_sha256"])
    def test_failure_retains_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            run(d,self.ap,fetcher=self.fetch,extractor=self.extract)
            def blocked(url,limit):raise PermissionError("403")
            r=run(d,self.ap,fetcher=blocked)
            self.assertEqual(r["sources"]["orillia_documents"]["status"],"INDEX_FAILED")
            self.assertEqual(len(list((Path(d)/"evidence").glob("*.json"))),1)
    def test_document_route_boundary(self):
        a={"automated_document_allowed":True,"internal_research_reuse_allowed":True,
           "document_routes":[{"host":"official.example","path_prefix":"/docs"}]}
        self.assertTrue(allowed_document("https://official.example/docs/a.pdf",a))
        self.assertFalse(allowed_document("https://official.example/docs2/a.pdf",a))
        self.assertFalse(allowed_document("https://official.example.evil/docs/a.pdf",a))
    def test_candidate_platform_links(self):
        html='<a href="/FileStream.ashx?DocumentId=1">Planning agenda</a><a href="/calendar.pdf">Council calendar</a><a href="/document/2">Minutes</a>'
        self.assertEqual(len(candidates(html,"https://example.org/")),2)
    def test_configurable_city(self):
        rows=registry([{"id":"ottawa_test","city":"Ottawa","url":"https://example.org/",
            "official_evidence":"https://example.org/evidence"}])
        self.assertIn("ottawa_test",rows)

if __name__=="__main__":
    unittest.main()
