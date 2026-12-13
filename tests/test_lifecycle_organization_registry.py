import unittest
from gta_lifecycle_organization_registry import build

class RegistryTests(unittest.TestCase):
    def test_identity_and_document_links(self):
        master={"projects":[{"id":"LC-001","name":"Plant"},{"id":"LC-002","name":"Unknown plant"}],
                "public_record_crosswalk":{"r1":{"project_id":"LC-001"},"r2":{"project_id":"LC-002"}}}
        rows=[{"id":"r1","company":"Example Ltd","source_url":"https://regulator.example/notice"},
              {"id":"r2","company":" example   ltd "}]
        dossiers=[{"id":"C101","record_id":"r1","markdown":"- Contractor: Builder Ltd\n- https://example.com/news"}]
        report=build(master,rows,dossiers)
        self.assertEqual(report["counts"]["candidate_labels"],2)
        self.assertEqual(report["counts"]["documents"],3)
        company=next(x for x in report["organizations"] if x["name"]=="Example Ltd")
        self.assertEqual(company["project_ids"],["LC-001","LC-002"])
        self.assertIsNone(company["official_website"])
        self.assertEqual(report["counts"]["verified_official_domains"],0)
        self.assertEqual(report["documents"][0]["evidence_urls"],["https://regulator.example/notice"])

    def test_no_fixed_company_limit_and_unresolved_document(self):
        rows=[{"id":str(i),"company":"Company "+str(i)} for i in range(2601)]
        rows.append({"id":"unknown","company":"Unknown"})
        report=build({"projects":[]},rows,[])
        self.assertEqual(report["counts"]["candidate_labels"],2601)
        self.assertEqual(report["counts"]["documents_without_candidate"],1)

if __name__=="__main__":
    unittest.main()
