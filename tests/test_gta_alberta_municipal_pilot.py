import datetime as dt
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import gta_alberta_municipal_pilot as pilot


class AlbertaPilotTests(unittest.TestCase):
    today = dt.date(2026, 11, 30)
    source = pilot.SOURCES[0]

    def record(self, **overrides):
        return dict(dict(permitnum="DP-123", applieddate="2026-11-28T00:00:00",
                         description="New industrial warehouse", address="100 Industrial Road",
                         statuscurrent="In Progress", category="Industrial"), **overrides)

    def test_baseline_and_change(self):
        initial, review = pilot.process(self.source, [self.record()], None, self.today, "t1")
        self.assertEqual(review[0]["change"], "BASELINE")
        self.assertEqual(review[0]["procurement_state"], "UNVERIFIED")
        changed, review = pilot.process(self.source, [self.record(description="Warehouse expansion and refrigeration")],
                                        initial, self.today, "t2")
        self.assertEqual(review[0]["change"], "CHANGED")
        self.assertEqual(changed["DP-123"]["first_observed_at"], "t1")

    def test_old_and_residential_and_closed_not_in_review(self):
        raw = [self.record(applieddate="2026-11-25T00:00:00"),
               self.record(permitnum="DP-124", description="Single detached house", category="Residential"),
               self.record(permitnum="DP-125", statuscurrent="Refused")]
        records, review = pilot.process(self.source, raw, None, self.today, "t")
        self.assertEqual(len(records), 2)
        self.assertEqual(review, [])

    def test_edmonton_approval_not_application(self):
        row = dict(city_file_number="ABC-1", permit_date="2026-11-29", description_of_development="Factory",
                   address="100 Industrial Road", status="Approved", permit_type="Major Development Permit")
        normalized = pilot.normalize(pilot.SOURCES[2], row, self.today)
        self.assertEqual(normalized["date_basis"], "approval_date")

    def test_failure_keeps_state_and_excludes_stale_review(self):
        with TemporaryDirectory() as folder:
            output = Path(folder)
            def good(source, start):
                return [self.record()] if source == self.source else []
            pilot.run(output, self.today, fetch=good)
            state = output / "calgary_development_state.json"
            before = state.read_bytes()
            def bad(source, start):
                raise ValueError("test network failure")
            status = pilot.run(output, self.today, fetch=bad)
            self.assertEqual(state.read_bytes(), before)
            self.assertTrue(all(s["status"] == "FAILED" for s in status))
            self.assertEqual(json.loads((output / "ALBERTA_STATUS.json").read_text())["five_day_candidates"], 0)

    def test_duplicate_and_invalid_date(self):
        with self.assertRaises(ValueError):
            pilot.process(self.source, [self.record(), self.record()], None, self.today, "t")
        with self.assertRaises(ValueError):
            pilot.normalize(self.source, self.record(applieddate="bad"), self.today)


if __name__ == "__main__":
    unittest.main()
