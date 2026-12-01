import datetime as dt
import unittest
from gta_alberta_research_queue import major_queue, municipal_queue, require_current

class AlbertaResearchQueueTests(unittest.TestCase):
    def test_announced_industrial_priority(self):
        base = dict(review_candidate=True, source_url="https://majorprojects.alberta.ca/",
                    project_name="Facility", stage="Under Construction", sector="Institutional")
        early = dict(base, project_id="2", stage="Announced", sector="Power", project_name="Power plant")
        later = dict(base, project_id="1")
        rows = major_queue([later, early, dict(early, project_id="3", review_candidate=False)])
        self.assertEqual([r["record_id"] for r in rows], ["2", "1"])
        self.assertEqual(rows[0]["source_event_date"], "")
        self.assertEqual(rows[0]["procurement_state"], "UNVERIFIED")

    def test_recent_municipal_and_failed_source(self):
        base = dict(source="calgary_development", record_id="1", source_date="2026-11-29",
                    description="Warehouse", source_url="https://data.calgary.ca/",
                    review_state="MANUAL_REVIEW_NOT_BUYER_READY")
        rows = municipal_queue([base, dict(base, record_id="2", source_date="2026-11-25"),
                                dict(base, source="failed"), dict(base, source_date="2026-12-01")],
                               {"calgary_development"}, dt.date(2026,11,30))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["procurement_state"], "UNVERIFIED")

    def test_stale_snapshot_held(self):
        today = dt.date(2026, 11, 30)
        require_current({"observed_at": "2026-11-30T22:30:00+00:00"}, today)
        with self.assertRaises(ValueError):
            require_current({"observed_at": "2026-11-30T01:00:00+00:00"}, today)
        with self.assertRaises(ValueError):
            require_current({"observed_at": "2026-11-30T12:00:00"}, today)
