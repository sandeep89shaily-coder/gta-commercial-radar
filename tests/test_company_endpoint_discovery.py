import unittest
from gta_company_endpoint_discovery import discover, name_domain_match

class DiscoveryTests(unittest.TestCase):
    def test_exact_evidence_and_ambiguous_names(self):
        report={"documents":[{"id":"d","evidence_urls":[
            "https://exampleengineering.ca/careers/",
            "https://canada.ca/news",
            "https://unrelated.example/careers",
            "https://exampleengineering.ca/news"]}],
            "organizations":[
                {"name":"Example Engineering Ltd.","document_ids":["d"],"project_ids":["LC-1"]},
                {"name":"Example Engineering / Partner JV","document_ids":["d"],"project_ids":["LC-1"]},
                {"name":"Unrelated Ltd","document_ids":[],"project_ids":[]}]}
        result=discover(report)
        self.assertEqual(result["counts"]["candidate_labels"],3)
        self.assertEqual(result["counts"]["labels_with_endpoint_evidence"],1)
        self.assertEqual(result["counts"]["labels_with_career_evidence"],1)
        self.assertEqual(result["counts"]["approved_sources"],0)
        self.assertEqual(len(result["organizations"][0]["candidates"]),2)
        self.assertFalse(any(r["automated_collection_approved"] for r in result["organizations"]))
    def test_external_directory_and_manual_career_evidence(self):
        report={"documents":[],"organizations":[
            {"name":"Employer Ltd","document_ids":[],"project_ids":[],
             "manual_endpoint_review":[{"careers":"https://employer.example/jobs","evidence":"https://employer.example"}]}]}
        result=discover(report,[{"name":" employer ltd ","website":"https://employer.example","evidence":"directory"}])
        self.assertEqual(len(result["organizations"][0]["candidates"]),2)
        self.assertEqual(result["counts"]["approved_sources"],0)
    def test_no_guesses_or_generic_matches(self):
        self.assertFalse(name_domain_match("Ontario Construction","ontarioconstruction.ca"))
        self.assertFalse(name_domain_match("Canada","canada.ca"))
        self.assertFalse(name_domain_match("ABC Inc","abc.ca"))

if __name__=="__main__":
    unittest.main()
