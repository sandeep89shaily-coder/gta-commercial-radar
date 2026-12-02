import tempfile
import unittest
from pathlib import Path
from gta_comintel_free_discovery import search,query_for

class FreeDiscoveryTest(unittest.TestCase):
    def test_permission_and_identity_gate_and_cache(self):
        row={"id":"R1","city":"Toronto","source_project_id":"26 276061",
             "address_or_company_site_unverified":"20 Bay St"}
        url="https://example.org/project"
        calls=[]
        def client(q):
            calls.append(q)
            return [{"url":url,"title":"Office project","seendate":"20261130T120000Z"}]
        def fetch(u,n):
            self.assertEqual(u,url)
            return b"<p>Toronto 20 Bay St renovation by Example Construction. Contact the project manager.</p>","text/html"
        with tempfile.TemporaryDirectory() as tmp:
            e,s=search([row],Path(tmp),client=client,fetcher=lambda *a:self.fail("unapproved fetch"))
            self.assertEqual(s["queries"],1)
            self.assertEqual(s["publisher_permission_held"],1)
            self.assertNotIn("excerpt",e["R1"][0])
            e,s=search([row],Path(tmp),client=client,fetcher=fetch,
                        approvals={url:{"automated_fetch_allowed":True,"internal_research_reuse_allowed":True,"rights_evidence":"test fixture"}})
            self.assertEqual(len(calls),1)
            self.assertEqual(s["cache_hits"],1)
            self.assertEqual(s["publisher_matches"],1)
            self.assertFalse(e["R1"][0]["publication"])
            self.assertIn("Example Construction",e["R1"][0]["excerpt"])
    def test_no_parcel_id_as_application(self):
        self.assertEqual(query_for({"city":"Welland","source_project_id":"123456789"}),"")
    def test_provider_error_stops_new_queries(self):
        def client(q):
            raise RuntimeError("429")
        rows=[{"id":"R1","city":"Toronto","address_or_company_site_unverified":"100 Front Street"},
              {"id":"R2","city":"Toronto","address_or_company_site_unverified":"200 Front Street"}]
        with tempfile.TemporaryDirectory() as tmp:
            e,s=search(rows,Path(tmp),client=client)
            self.assertEqual(s["queries"],1)
            self.assertEqual(s["failures"],1)
            self.assertEqual(e,{})
            self.assertTrue(s["provider_circuit_open"])
            self.assertEqual(s["unsearched"],2)

    def test_one_query_error_does_not_stop_other_candidates(self):
        calls=[]
        def client(q):
            calls.append(q)
            if len(calls)==1:
                raise ValueError("GDELT_INVALID_RESPONSE")
            return [{"url":"https://example.org/second","title":"Second"}]
        rows=[{"id":"R1","city":"Toronto","address_or_company_site_unverified":"100 Front Street"},
              {"id":"R2","city":"Toronto","address_or_company_site_unverified":"200 Front Street"}]
        with tempfile.TemporaryDirectory() as tmp:
            e,s=search(rows,Path(tmp),client=client)
            self.assertEqual(s["queries"],2)
            self.assertEqual(s["failures"],1)
            self.assertEqual(s["candidates_searched"],1)
            self.assertEqual(s["unsearched"],1)
            self.assertIn("R2",e)
            self.assertFalse(s["provider_circuit_open"])
