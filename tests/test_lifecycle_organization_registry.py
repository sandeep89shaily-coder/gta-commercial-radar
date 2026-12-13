import unittest
from gta_lifecycle_organization_registry import build, identity_review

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


    def test_party_tables_keep_explicit_roles_and_ignore_unknown_or_equipment(self):
        body = """## Contract ledger
| Package | Award / participant | Financial basis |
|---|---|---|
| Design | Builder Ltd / Engineer Inc | Undisclosed |
| Works | Contractor not verified | Unknown |
## Equipment
| Item | Quantity |
|---|---|
| Pump | 3 |
## Named parties
| Organization | Role |
|---|---|
| Operator Ltd | Owner |
"""
        result = build({"projects":[]}, [], [{"id":"C999","markdown":body}])
        self.assertEqual({r["name"] for r in result["organizations"]},
                         {"Builder Ltd / Engineer Inc", "Operator Ltd"})
        self.assertTrue(all(r["access_status"] == "PENDING_VERIFICATION"
                            for r in result["organizations"]))

    def test_alias_review_preserves_identities_and_access_gate(self):
        rows = [{"id":str(i), "company":name} for i, name in enumerate(
            ["Example Inc.", "Example Ltd", "Example Canada Ltd", "Example / Partner JV"])]
        report = identity_review(build({"projects":[]}, rows, []), [
            {"name":"Example Ltd", "website":"https://example.com",
             "automated_collection_approved":False},
            {"name":"Example Group", "website":"https://example.com"}])
        self.assertEqual(report["counts"]["candidate_labels"], 4)
        self.assertEqual(report["counts"]["possible_alias_groups"], 1)
        self.assertEqual(report["possible_alias_groups"][0]["labels"], ["Example Inc.", "Example Ltd"])
        self.assertEqual(report["counts"]["exact_labels_with_manual_endpoint_review"], 1)
        self.assertEqual(report["counts"]["unmatched_endpoint_reviews"], 1)
        self.assertEqual(report["counts"]["automated_sources_approved"], 0)
        self.assertTrue(all(x["official_website"] is None for x in report["organizations"]))

if __name__=="__main__":
    unittest.main()
