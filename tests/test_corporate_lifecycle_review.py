import unittest
from gta_corporate_lifecycle_review import match_signal,location_matches
class CorporateLifecycleTest(unittest.TestCase):
    def setUp(self):
        self.p=[{"project_id":"LC-001","name":"Example Metals Aurora smelter modernization","location":"Sudbury","source_urls":["https://example.org/a"]},{"project_id":"LC-002","name":"Example Metals Aurora smelter modernization","location":"Timmins","source_urls":[]}]
        self.r={"signal_id":"test","company":"Example Metals Inc","location_mentioned":"Sudbury","source_url":"https://example.org/b","evidence_excerpt":"Aurora smelter modernization and construction"}
    def test_city_and_name(self):
        out=match_signal(self.r,self.p)
        self.assertEqual([m["project_id"] for m in out["candidates"]],["LC-001"])
        self.assertIsNone(out["confirmed_project_id"])
        self.assertFalse(out["publication"])
    def test_province_only(self):
        self.r["location_mentioned"]="Ontario"
        self.assertEqual(match_signal(self.r,self.p)["candidates"],[])
    def test_source_only_review(self):
        self.r.update(location_mentioned="Ontario",source_url="https://example.org/a")
        self.assertEqual(match_signal(self.r,self.p)["candidates"][0]["qualification"],"CANDIDATE_ONLY")
    def test_location_boundary(self):
        self.assertFalse(location_matches("York","North Yorkshire"))
        self.assertTrue(location_matches("Sault Ste. Marie","Sault Ste Marie, Ontario"))
    def test_unmatched(self):
        self.r.update(company="Other Co",evidence_excerpt="new equipment")
        self.assertEqual(match_signal(self.r,self.p)["status"],"UNMATCHED_REVIEW_REQUIRED")
if __name__=="__main__": unittest.main()
