"""Integrated launcher acceptance: source collection once, bounded pilots, honest holds."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gta_monday_full_run as monday


class MondayIntegrationTests(unittest.TestCase):
    def test_stage_order_one_collection_no_second_paid_ai_or_unbounded_ero(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            stages = monday.stages(ws, ws / "GTA_RADAR_RESULTS")
            self.assertEqual([s[0] for s in stages], [
                "daily_radar", "industrial_equipment", "commercial_activation",
                "facility_evidence", "toronto_20_source_research",
                "council_agenda_intelligence",
                "industrial_investment_and_contacts", "official_industrial_announcements",
                "industrial_fulltext_news", "feddev_all40_evidence",
                "feddev_recipient_evidence_import", "lifecycle_organization_review",
                "company_hiring_and_website_changes", "equipment_commercial_index",
                "ai_harness_adaptive"])
            self.assertEqual(sum("gta_total_intelligence_run.py" in s[1]
                                 for s in stages), 1)
            self.assertEqual(sum("gta_agent_harness.py" in s[1]
                                 for s in stages), 1)
            industrial = stages[1][1]
            self.assertEqual(industrial[industrial.index("--limit") + 1], "10")
            council_stage = next(args for name, args, _ in stages
                                 if name == "council_agenda_intelligence")
            self.assertIn("--fetch-brampton-featured", council_stage)
            self.assertIn("--fetch-brampton-official-gis", council_stage)
            self.assertIn("--fetch-mississauga-pdc", council_stage)
            self.assertIn("--fetch-toronto-official-agendas", council_stage)
            self.assertIn("--fetch-toronto-schedule", council_stage)
            self.assertIn("--fetch-toronto-planning-notices", council_stage)
            history_stage = next(args for name, args, _ in monday.stages(
                ws, ws / "GTA_RADAR_RESULTS", skip_collection=True)
                if name == "council_agenda_intelligence")
            self.assertNotIn("--fetch-brampton-featured", history_stage)
            self.assertNotIn("--fetch-brampton-official-gis", history_stage)
            self.assertNotIn("--fetch-mississauga-pdc", history_stage)
            self.assertNotIn("--fetch-toronto-official-agendas", history_stage)
            self.assertNotIn("--fetch-toronto-schedule", history_stage)
            self.assertNotIn("--fetch-toronto-planning-notices", history_stage)
            harness = next(args for name, args, _ in stages
                           if name == "ai_harness_adaptive")
            self.assertIn("--paid", harness)
            self.assertEqual(harness[harness.index("--max-projects") + 1], "10")
            investment = next(args for name, args, _ in stages
                              if name == "industrial_investment_and_contacts")
            self.assertIn("--paid", investment)
            self.assertNotIn("--paid", monday.stages(
                ws, ws / "GTA_RADAR_RESULTS", skip_collection=True)[-1][1])
            self.assertNotIn("--fetch", stages[3][1])
            self.assertNotIn("--live-ckan", stages[3][1])
            self.assertNotIn("--fetch", stages[4][1])

    def test_complete_run_writes_fifteen_stage_manifest_and_html(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            calls = []
            def fake_run(command, **kwargs):
                calls.append(command)
                return type("Result", (), {"returncode": 0})()
            with patch.object(monday, "find_workspace", return_value=ws):
                result = monday.execute(ws, runner=fake_run)
            self.assertEqual(result, 0)
            self.assertEqual(len(calls), 15)
            report = json.loads((ws / "GTA_RADAR_RESULTS" /
                "MONDAY_FULL_RADAR" / monday.REPORT).read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "ALL_STAGES_RAN_REVIEW_ONLY")
            self.assertTrue(report["fresh_collection_verified"])
            self.assertEqual(report["stage_successes"], 15)
            self.assertEqual(report["ai_harness_mode"], "ADAPTIVE_RESEARCH_SHARED_BUDGET")
            self.assertFalse(report["deepseek_guard_diagnostic"]["provider_billing_verified"])
            self.assertEqual(report["archive_status"], "CREATED_REVIEW_ONLY")
            self.assertTrue(Path(report["run_archive"]).is_file())
            self.assertIn("GTA_RADAR_EXPORTS", report["run_archive"])
            self.assertFalse(report["buyer_verified_by_integration"])
            self.assertFalse(report["open_supplier_contract_verified_by_integration"])
            self.assertFalse(report["outreach_performed"])
            self.assertTrue((ws / "GTA_RADAR_RESULTS" /
                             "MONDAY_FULL_RADAR" / monday.INDEX).is_file())

    def test_failures_are_visible_and_do_not_stop_remaining_review_stages(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            calls = []
            def fail_first(command, **kwargs):
                calls.append(command)
                return type("Result", (), {
                    "returncode": 2 if len(calls) in (1, 3) else 0
                })()
            with patch.object(monday, "find_workspace", return_value=ws):
                code = monday.execute(ws, runner=fail_first)
            self.assertEqual(code, 2)
            self.assertEqual(len(calls), 14)
            self.assertTrue(any("gta_industrial_fulltext_discovery.py" in str(c) for c in calls))
            self.assertTrue(any("gta_feddev_all40_audit.py" in str(c) for c in calls))
            self.assertTrue(any("gta_official_industrial_announcement_monitor.py" in str(c) for c in calls))
            self.assertFalse(any("gta_investment_contact_daily_bridge.py" in str(c) for c in calls))
            record = json.loads((ws / "GTA_RADAR_RESULTS" /
                "MONDAY_FULL_RADAR" / monday.REPORT).read_text(encoding="utf-8"))
            self.assertFalse(record["fresh_collection_verified"])
            self.assertEqual(record["failed_stages"],
                             ["daily_radar", "commercial_activation"])
            self.assertEqual(record["status"], "REVIEW_COMPLETED_WITH_FAILURES")

    def test_partial_collection_runs_independent_lanes_without_paid_contact_bridge(self):
        with tempfile.TemporaryDirectory() as td:
            ws=Path(td); calls=[]
            def partial(command, **kwargs):
                calls.append(command)
                return type("Result", (), {"returncode":2 if len(calls)==1 else 0})()
            with patch.object(monday,"find_workspace",return_value=ws), patch.object(monday,"partial_collection_usable",return_value=True):
                code=monday.execute(ws,runner=partial)
            self.assertEqual(code,2)
            self.assertEqual(len(calls),15)
            bridge=next(c for c in calls if "gta_investment_contact_daily_bridge.py" in str(c))
            self.assertNotIn("--paid",bridge)
            self.assertTrue(any("gta_feddev_all40_audit.py" in str(c) for c in calls))

    def test_optional_stage_errors_are_in_archived_status_without_false_failure(self):
        import zipfile
        with tempfile.TemporaryDirectory() as td:
            ws=Path(td)
            results=ws/"GTA_RADAR_RESULTS"
            def successful_with_optional_errors(command, **kwargs):
                script=Path(command[1]).name
                if script=="gta_total_intelligence_run.py":
                    (results/"GTA_RADAR_DISCOVERY_RUN_STATUS.json").write_text(json.dumps({
                        "status":"INTEGRATED_INTELLIGENCE_READY_WITH_OPTIONAL_FAILURES",
                        "completed":True,"collection_exit_code":0,
                        "collector_status":"SUCCESS","code_check_status":"OK_UP_TO_DATE",
                        "optional_stage_failures":["meeting_brampton"],
                        "required_stage_failures":[]}),encoding="utf-8")
                    (results/"GTA_RADAR_INTEGRATED_INTELLIGENCE_STATUS.json").write_text(json.dumps({
                        "status":"PARTIAL_REVIEW_REQUIRED",
                        "failed_stages":["meeting_brampton"],
                        "required_failed_stages":[],
                        "optional_failed_stages":["meeting_brampton"],
                        "blocked_sources":[],
                        "stages":[{"stage":"meeting_brampton","status":"FAILED",
                                   "required":False,"error":"PermissionError:Blocked by source"}]
                    }),encoding="utf-8")
                return type("Result",(),{"returncode":0})()
            with patch.object(monday,"find_workspace",return_value=ws):
                self.assertEqual(monday.execute(ws,runner=successful_with_optional_errors),0)
            manifest=json.loads((results/"MONDAY_FULL_RADAR"/monday.REPORT).read_text())
            self.assertEqual(manifest["stage_successes"],15)
            self.assertEqual(manifest["failed_stages"],[])
            self.assertEqual(manifest["status"],
                             "ALL_STAGES_RAN_WITH_SOURCE_WARNINGS_REVIEW_ONLY")
            self.assertEqual(manifest["optional_source_warnings"]["optional_failed_stages"],
                             ["meeting_brampton"])
            self.assertEqual(manifest["daily_radar_diagnostics"]["integrated"]["stage_errors"][0]["required"],False)
            with zipfile.ZipFile(manifest["run_archive"]) as package:
                snapshot=json.loads(package.read("RUN_ARCHIVE_MANIFEST.json"))
            self.assertEqual(snapshot["freshness_gate"],
                             "FRESH_COLLECTION_EXECUTION_WITH_PARTIAL_SOURCES_NOT_VERIFIED")
            self.assertEqual(snapshot["optional_source_warnings"]["optional_failed_stages"],
                             ["meeting_brampton"])

    def test_historical_only_mode_cannot_claim_new_collection(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            def fake_run(command, **kwargs):
                return type("Result", (), {"returncode": 0})()
            with patch.object(monday, "find_workspace", return_value=ws):
                self.assertEqual(monday.execute(ws, skip_collection=True,
                                                runner=fake_run), 0)
            report = json.loads((ws / "GTA_RADAR_RESULTS" /
                "MONDAY_FULL_RADAR" / monday.REPORT).read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "SAVED_DATA_REVIEW_ONLY_NO_NEW_COLLECTION")
            self.assertFalse(report["collection_performed"])
            self.assertFalse(report["fresh_collection_verified"])
            self.assertEqual(report["ai_harness_mode"], "FREE_PREFLIGHT")
            self.assertEqual(len(report["stages"]), 9)
            historical = {name for name, _, _ in monday.stages(ws, ws / "GTA_RADAR_RESULTS", skip_collection=True)}
            self.assertNotIn("lifecycle_organization_review", historical)
            self.assertNotIn("company_hiring_and_website_changes", historical)

    def test_fresh_collector_failure_skips_paid_investment_research(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            calls = []
            def fail_collector(command, **kwargs):
                calls.append(Path(command[1]).name)
                return type("Result", (), {
                    "returncode": 2 if len(calls) == 1 else 0})()
            with patch.object(monday, "find_workspace", return_value=ws):
                self.assertEqual(monday.execute(ws, runner=fail_collector), 2)
            self.assertNotIn("gta_investment_contact_daily_bridge.py", calls)
            report = json.loads((ws / "GTA_RADAR_RESULTS" /
                "MONDAY_FULL_RADAR" / monday.REPORT).read_text())
            self.assertEqual(
                report["investment_contact_diagnostics"]["status"],
                "SKIPPED_NO_FRESH_COLLECTION")
            self.assertFalse(report["fresh_collection_verified"])

    def test_refuses_more_than_ten_notice_fetches(self):
        with self.assertRaises(ValueError):
            monday.execute(industrial_limit=11)
        with self.assertRaises(ValueError):
            monday.execute(industrial_limit=-1)


    def test_archive_error_fails_manual_release_without_suppressing_stage_logs(self):
        import gta_daily_result_archive as snapshot
        with tempfile.TemporaryDirectory() as td:
            ws=Path(td)
            def all_pass(command,**kwargs):
                return type("Result",(),{"returncode":0})()
            with patch.object(monday,"find_workspace",return_value=ws), \
                 patch.object(snapshot,"create",side_effect=OSError("archive drive full")):
                result=monday.execute(ws,runner=all_pass)
            self.assertEqual(result,2)
            state=json.loads((ws/"GTA_RADAR_RESULTS"/"MONDAY_FULL_RADAR"/
                              monday.REPORT).read_text())
            self.assertEqual(state["archive_status"],"FAILED_NOT_PACKAGED")
            self.assertEqual(state["stage_successes"],15)
            self.assertEqual(state["status"],"ALL_STAGES_RAN_REVIEW_ONLY")
            self.assertIn("archive drive full",state["archive_error"])

    def test_manual_desktop_shortcuts_safe_update_before_collection(self):
        root=Path(monday.__file__).resolve().parent
        batch=(root/"RUN_GTA_RADAR_TODAY.bat").read_text(encoding="utf-8")
        self.assertLess(batch.index("desktop_update.py"),batch.index("gta_monday_full_run.py"))
        self.assertIn('if errorlevel 1 (',batch)
        self.assertIn("exit /b 3",batch)
        for alias in ("RUN_TOTAL_INTELLIGENCE_TODAY.bat",
                      "RUN_ALL_GTA_RADAR_MONDAY.bat"):
            text=(root/alias).read_text(encoding="utf-8")
            self.assertIn("RUN_GTA_RADAR_TODAY.bat",text)

    @unittest.skipUnless(os.name == "nt", "Requires Windows cmd.exe")
    def test_launcher_survives_updater_replacing_its_batch_file(self):
        root = Path(monday.__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix="Radar launcher ") as directory:
            folder = Path(directory)
            launcher = folder / "RUN_GTA_RADAR_TODAY.bat"
            shutil.copyfile(root / launcher.name, launcher)
            (folder / "desktop_update.py").write_text(
                "from pathlib import Path\n"
                "Path('RUN_GTA_RADAR_TODAY.bat').write_text('@echo off\\nexit /b 91\\n')\n",
                encoding="utf-8")
            (folder / "gta_monday_full_run.py").write_text(
                "import sys\n"
                "assert sys.argv[1:] == ['--unattended', '--package-pilot', '--workspace', 'New Data']\n"
                "print('COLLECTOR_STARTED')\n"
                "raise SystemExit(7)\n", encoding="utf-8")
            run = subprocess.run(
                '"' + os.environ.get("COMSPEC", "cmd.exe") +
                '" /d /c RUN_GTA_RADAR_TODAY.bat --unattended --package-pilot --workspace "New Data"',
                cwd=folder, capture_output=True, text=True, timeout=30)
            self.assertIn("COLLECTOR_STARTED", run.stdout, run.stderr)
            self.assertEqual(run.returncode, 7, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
