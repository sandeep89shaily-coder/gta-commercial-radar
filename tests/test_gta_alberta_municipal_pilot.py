import datetime as dt
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, MagicMock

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
        normalized = pilot.normalize(next(s for s in pilot.SOURCES if s["key"] == "edmonton_development"), row, self.today)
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

    def test_red_deer_csv_date_scope_and_provenance(self):
        raw = ("PermitNumber,PermitDate,Description,ADDRESS,STATUS,Type,SubType,Value,Contractor\n"
               "BP-1,2026-11-29,New warehouse,100 Industrial Road,Issued,Commercial,New,500000,Do not retain\n"
               "BP-2,2026-01-01,Old warehouse,200 Industrial Road,Issued,Commercial,New,100,Private\n").encode()
        rows = pilot.parse_red_deer_csv(raw, self.today - dt.timedelta(days=89))
        self.assertEqual(len(rows), 1)
        self.assertNotIn("Contractor", rows[0])
        record = pilot.normalize(pilot.SOURCES[-1], rows[0], self.today)
        self.assertEqual(record["city"], "Red Deer")
        self.assertIn("Red Deer", record["attribution"])
        self.assertEqual(record["source_url"], "https://data.reddeer.ca/buildingpermits")
        with self.assertRaises(ValueError):
            pilot.parse_red_deer_csv(raw.replace(b"2026-11-29", b"11/12/2026"), self.today)

    def test_calgary_land_use_keeps_industrial_zoning_signal(self):
        source = next(s for s in pilot.SOURCES if s["key"] == "calgary_land_use")
        raw = self.record(description="Land use redesignation", permittype="Land Use", proposedlud="I-G")
        record = pilot.normalize(source, raw, self.today)
        self.assertEqual(record["date_basis"], "land_use_application_date")
        self.assertEqual(record["procurement_state"], "UNVERIFIED")
        self.assertIsNone(pilot.normalize(source, dict(raw, proposedlud="R-CG"), self.today))

    def test_checked_redirect_rejects_other_hosts_and_downgrade(self):
        origin = "https://data.reddeer.ca/download"
        self.assertEqual(pilot.checked_redirect(origin, "/files/permits.csv"),
                         "https://data.reddeer.ca/files/permits.csv")
        for target in ("https://other.example/file", "http://data.reddeer.ca/file",
                       "https://data.reddeer.ca.evil.example/file", "", origin):
            with self.subTest(target=target), self.assertRaises(ValueError):
                pilot.checked_redirect(origin, target)

    def test_transient_timeout_retries_once(self):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status_code = 200
        response.iter_content.return_value = [b"ok"]
        with patch.object(pilot.requests, "get", side_effect=[pilot.requests.exceptions.Timeout(), response]) as get, patch.object(pilot.time, "sleep"):
            self.assertEqual(pilot.read_response("https://data.edmonton.ca/test"), b"ok")
            self.assertEqual(get.call_count, 2)

    def test_access_denied_is_not_retried(self):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status_code = 403
        with patch.object(pilot.requests, "get", return_value=response) as get:
            with self.assertRaisesRegex(ValueError, "HTTP_403"):
                pilot.read_response("https://data.edmonton.ca/test")
            self.assertEqual(get.call_count, 1)

    def test_lethbridge_building_classification_not_invented_scope(self):
        source = next(s for s in pilot.SOURCES if s["key"] == "lethbridge_building")
        raw = ("FOLDERNUMBER,APPLICATIONDATE,ADDRESS,FOLDERSTATUS,STATSCANADABUILDINGCODEDESC,STATSCANADAWORKCODEDESC,CONSTRUCTIONVALUE\n"
               "BP-1,2026-11-29,100 Industrial Road,Issued,Industrial Warehouse,New Construction,500000\n").encode()
        rows = pilot.parse_lethbridge(source, raw, self.today - dt.timedelta(days=89))
        self.assertEqual(len(rows), 1)
        record = pilot.normalize(source, rows[0], self.today)
        self.assertEqual(record["description"], "Industrial Warehouse")
        self.assertEqual(record["date_basis"], "application_date")
        self.assertEqual(record["procurement_state"], "UNVERIFIED")

    def test_csv_dates_require_consistent_unambiguous_order(self):
        self.assertEqual(pilot.resolved_csv_dates(["11/29/2026 12:00:00 AM", "11/12/2026"]),
                         [dt.date(2026, 11, 29), dt.date(2026, 11, 12)])
        self.assertEqual(pilot.resolved_csv_dates(["29/11/2026", "12/11/2026"]),
                         [dt.date(2026, 11, 29), dt.date(2026, 11, 12)])
        for values in (["11/12/2026"], ["29/11/2026", "11/29/2026"], ["2026-99-01"]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                pilot.resolved_csv_dates(values)

    def test_exclude_home_based_business(self):
        self.assertIsNone(pilot.normalize(self.source,
                         self.record(description="Home based business office"), self.today))


if __name__ == "__main__":
    unittest.main()
