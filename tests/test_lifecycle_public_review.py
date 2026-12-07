import unittest
from gta_lifecycle_public_review import candidates


class LifecyclePublicReviewTests(unittest.TestCase):
    def test_candidate_is_not_verified_and_different_city_is_held(self):
        row = {"id":"notice-1", "title":"North York General patient care tower",
               "city":"Toronto", "company":"North York General Hospital",
               "scope":"Design team selected", "source_url":"https://example.org/notice",
               "source_date":"2026-12-05"}
        projects = [
            {"project_id":"LC-102", "name":"North York General Hospital inpatient redevelopment", "location":"Toronto"},
            {"project_id":"LC-103", "name":"North York General Hospital other site", "location":"Ottawa"},
            {"project_id":"LC-104", "name":"Unrelated facility", "location":"Ottawa",
             "source_urls":["https://example.org/notice"]},
        ]
        result = candidates([row], projects)[0]
        self.assertEqual(result["status"], "IDENTITY_REVIEW_REQUIRED")
        self.assertEqual({c["project_id"] for c in result["candidates"]}, {"LC-102","LC-104"})
        self.assertTrue(all(c["qualification"] == "CANDIDATE_ONLY" for c in result["candidates"]))

    def test_single_common_name_is_not_a_match(self):
        row = {"id":"notice-2", "title":"Hitachi truck manufacturing", "city":"London",
               "source_url":"https://example.org/trucks", "source_date":"2026-12-05"}
        p = {"project_id":"LC-003", "name":"Hitachi Energy", "location":"London"}
        result = candidates([row], [p])[0]
        self.assertEqual(result["status"], "UNMATCHED_REVIEW_REQUIRED")
        self.assertFalse(result["candidates"])


    def test_daily_queue_preserves_separate_run_outputs(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import gta_lifecycle_public_review as review
        payload = {"schema":1, "qualification":"INTERNAL_REVIEW_ONLY",
                   "record_count":1, "records":[{"record_id":"notice-1"}]}
        with tempfile.TemporaryDirectory() as temp, patch.object(review, "build_payload", return_value=payload):
            a = review.run_daily(temp)
            b = review.run_daily(temp)
            self.assertNotEqual(a["output"], b["output"])
            self.assertFalse(a["publication"])
            self.assertNotIn("records", a)
            path = Path(temp) / "PROJECT_LIFECYCLE_REVIEW" / a["output"]
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), payload)

if __name__ == "__main__":
    unittest.main()
