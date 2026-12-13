import json,tempfile,unittest
from pathlib import Path
import gta_cross_source_lifecycle_review as c
PROJECTS=[{"project_id":"LC-001","name":"Example Precision Works","location":"Sudbury","source_urls":["https://example.invalid/catalogue"]}]
class CrossSourceTest(unittest.TestCase):
    def test_group_distinct_sources_and_dedup(self):
        sec={"signal_id":"a","company":"Example Precision Works","evidence_excerpt":"Expansion","location_mentioned":"Sudbury","source_url":"https://example.invalid/filing","filing_date":"2026-12-12"}
        grant={"signal_id":"b","company":"Example Precision Works","title":"Equipment upgrade","recipient_city":"Sudbury","source_url":"https://example.invalid/catalogue","agreement_event_date":"2026-12-10"}
        r=c.build([("SEC",sec),("GRANTS",grant),("GRANTS",grant)],PROJECTS)
        self.assertEqual(len(r["evidence"]),2)
        self.assertEqual(r["project_review_groups"][0]["source_count"],2)
        self.assertTrue(all(x["confirmed_project_id"] is None for x in r["evidence"]))
    def test_catalogue_does_not_match_unrelated_company(self):
        grant={"signal_id":"b","company":"Other Ltd","title":"Equipment upgrade","recipient_city":"Toronto","source_url":"https://example.invalid/catalogue"}
        r=c.build([("GRANTS",grant)],PROJECTS)
        self.assertEqual(len(r["unmatched_evidence_ids"]),1)
    def test_stale_files_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"FREE_CORPORATE_SOURCE_REVIEW/grants"
            root.mkdir(parents=True)
            (root/"GTA_RADAR_FEDERAL_GRANT_REVIEW.json").write_text(json.dumps({"records":[{"bad":"stale"}]}))
            r=c.run(d,{},{"status":"REVIEW_LANES_EVALUATED","sources":{"federal_grants":{"status":"HELD"}}},projects=PROJECTS)
            self.assertEqual(r["status"],"NO_CURRENT_SOURCE_REVIEW")
if __name__=="__main__":unittest.main()
