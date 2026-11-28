import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gta_discovery_run as discovery
import gta_monday_full_run as monday
import gta_package_pilot as pilot


class TodaySourceOnlyTests(unittest.TestCase):
    def test_full_run_keeps_live_steps_without_paid_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            commands = []

            def execute(command, **kwargs):
                commands.append(command)
                return type("Completed", (), {"returncode": 0})()

            with patch.object(monday, "find_workspace", return_value=root), patch(
                    "gta_ai_top10_reranker.run", side_effect=AssertionError("Unexpected model stage")):
                self.assertEqual(monday.execute(root, runner=execute, allow_paid=False), 0)
            self.assertIn("--no-paid-ai", commands[0])
            self.assertTrue(any("--fetch-brampton-featured" in cmd for cmd in commands))
            self.assertTrue(all("--paid" not in cmd for cmd in commands))
            status = root / "GTA_RADAR_RESULTS" / "MONDAY_FULL_RADAR" / monday.REPORT
            self.assertFalse(json.loads(status.read_text())["paid_ai_enabled"])

    def test_discovery_passes_no_ai_to_live_collector_and_integrator(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)

            def collector(command, **kwargs):
                self.assertIn("--no-ai", command)
                self.assertNotIn("--selective-ai", command)
                (root / "GTA_RADAR_RESULTS" / discovery.WATCH).touch()
                return type("Completed", (), {"returncode": 0})()

            def integrate(results, *, allow_paid):
                self.assertFalse(allow_paid)
                return {"status": "INTEGRATED_REVIEW_READY"}

            with patch.object(discovery, "find_workspace", return_value=root):
                result = discovery.execute(root, runner=collector,
                    preflight=lambda *args, **kw: {"ok": True},
                    list_builder=lambda *args: dict(new_or_changed_source_records=0,
                        initial_public_contact_hints=0, manual_review_csv="", manual_review_html=""),
                    integrator=integrate, allow_paid=False)
            self.assertEqual(result, 0)

    def test_missing_baseline_is_reported_without_inventing_packages(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = pilot.run(root, baseline_path=root / "missing.zip",
                               today=dt.date(2026, 11, 28))
            self.assertEqual(result["status"], "IMPORTED_BASELINE_MISSING")
            self.assertEqual(result["verified_open_packages"], 0)
            self.assertEqual(result["projects"], 0)
