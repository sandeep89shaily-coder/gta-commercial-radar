import json
import unittest
from gta_company_ats import normalize, valid_endpoint, ontario_location

class ATSFormatsTests(unittest.TestCase):
    def test_greenhouse_explicit_ontario(self):
        rows=[{"id":1,"title":"Technician","location":{"name":"Brampton, ON, Canada"},"absolute_url":"https://example.com/jobs/1"},
              {"id":2,"title":"Engineer","location":{"name":"Calgary, Alberta"},"absolute_url":"https://example.com/jobs/2"},
              {"id":3,"title":"Engineer","location":{"name":"Ontario, CA"},"absolute_url":"https://example.com/jobs/3"}]
        jobs=json.loads(normalize(json.dumps({"jobs":rows,"meta":{"total":3}}),"greenhouse"))["jobs"]
        self.assertEqual([j["id"] for j in jobs],["1"])
        self.assertEqual(jobs[0]["province"],"ON")
        self.assertEqual(jobs[0]["city"],"Brampton")
        with self.assertRaises(ValueError):
            normalize(json.dumps({"jobs":rows,"meta":{"total":5}}),"greenhouse")
    def test_lever_multi_location(self):
        rows=[{"id":"x","text":"Engineer","hostedUrl":"https://jobs.lever.co/example/x",
               "categories":{"location":"Vancouver, BC","allLocations":["Vancouver, BC","Toronto, Ontario"]}}]
        jobs=json.loads(normalize(json.dumps(rows),"lever"))["jobs"]
        self.assertEqual(jobs[0]["city"],"Toronto")
        with self.assertRaises(ValueError):
            normalize(json.dumps(rows+rows),"lever")
    def test_endpoint_shape_and_location(self):
        self.assertTrue(valid_endpoint("https://api.lever.co/v0/postings/example?mode=json","lever"))
        self.assertFalse(valid_endpoint("https://api.lever.co/v0/postings/example?mode=json&limit=1","lever"))
        self.assertTrue(valid_endpoint("https://boards-api.greenhouse.io/v1/boards/example/jobs","greenhouse"))
        self.assertFalse(valid_endpoint("https://example.com/v1/boards/example/jobs","greenhouse"))
        self.assertIsNone(ontario_location("Toronto"))
        self.assertIsNone(ontario_location("Ontario, California"))
        self.assertIsNone(ontario_location("Canada Remote"))
if __name__=="__main__":
    unittest.main()
