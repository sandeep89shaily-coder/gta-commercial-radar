import json
import unittest
from gta_comintel_contact_queue import build, related_source_records

class ContactQueueTests(unittest.TestCase):
    def test_no_permission_no_network_and_every_candidate_has_gap_queue(self):
        rows=[{"id":"R"+str(i),"city":"Hamilton","company_source_claim":"Example Steel","scope":"Industrial expansion"} for i in range(35)]
        out,stats=build(rows,{},lambda *a,**k:self.fail("unexpected model call"),
                         fetcher=lambda *a:self.fail("unexpected source call"))
        self.assertEqual(len(out),35)
        self.assertEqual(stats["approved_page_fetches"],0)
        self.assertIn("named_professional_and_designation",out[0]["missing_fields"])
        self.assertFalse(out[0]["publication"])

    def test_approved_source_only_literal_contacts_and_corporate_routes(self):
        url="https://examplesteel.ca/contact"
        rows=[{"id":"R1","city":"Hamilton","company_source_claim":"Example Steel","scope":"Industrial expansion"}]
        approvals={url:{"company":"Example Steel","automated_fetch_allowed":True,"internal_research_reuse_allowed":True,"public_business_contact_research_allowed":True,"rights_evidence":"fixture"}}
        def fetch(u,n):
            self.assertEqual(u,url)
            return b"<p>Example Steel</p><p>Maria Smith Director of Engineering</p><p>Contact office phone 905-555-0123 email sales@examplesteel.ca or personal@gmail.com</p>","text/html"
        def model(*a,**kw):
            return {"message":{"content":json.dumps({"contacts":[
              {"source_index":0,"person":"Maria Smith","title":"Director of Engineering","quote":"Maria Smith Director of Engineering"},
              {"source_index":0,"person":"Fake Person","title":"Procurement Manager","quote":"Fake Person Procurement Manager"}]})}}
        out,stats=build(rows,approvals,model,fetcher=fetch)
        self.assertEqual(stats["candidates_with_all_contact_fields"],1)
        self.assertEqual(len(out[0]["named_contacts"]),1)
        self.assertEqual({x["value"] for x in out[0]["public_business_routes"]},{"905-555-0123","sales@examplesteel.ca"})
        self.assertFalse(out[0]["buyer_verified"])
        self.assertEqual(out[0]["named_contacts"][0]["project_relationship"],"COMPANY_ROLE_ONLY_PROJECT_RELATION_UNVERIFIED")

    def test_source_fallback_needs_same_city_exact_anchor_and_distinct_url(self):
        a={"id":"R1","city":"Hamilton","company_source_claim":"Example Steel","source_url":"https://example.org/a"}
        b=dict(a,id="R2",source_url="https://example.org/b")
        c=dict(a,id="R3",city="London",source_url="https://example.org/c")
        self.assertEqual([r["id"] for r in related_source_records([a,b,c])["R1"]],["R2"])
