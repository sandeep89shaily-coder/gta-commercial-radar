"""One manual Monday run: existing Radar + all four isolated intelligence pilots.

Runs the existing collector once, then read-only pilot stages on that workspace.
Industrial ERO fetch is robots-gated, limited to <=10 notices. Paid research
uses a shared budget when enabled and can be disabled for the entire run.
Each stage gets a log and status; failed stages never become verified leads.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import html
import json
import subprocess
import sys
from pathlib import Path

from v6_daily_pipeline import find_workspace

ROOT = Path(__file__).resolve().parent
REPORT = "MONDAY_FULL_RADAR_STATUS.json"
INDEX = "MONDAY_FULL_RADAR_REPORT.html"


def partial_collection_usable(exit_code, diagnostics):
    """Admit current partial evidence to research, not release or paid gates."""
    d = diagnostics.get("discovery", {})
    i = diagnostics.get("integrated", {})
    c = diagnostics.get("collector", {})
    return (exit_code == 2
            and d.get("status") == "INTEGRATED_PARTIAL_REVIEW_REQUIRED"
            and d.get("collection_exit_code") == 1
            and d.get("collector_status") == "PARTIAL"
            and d.get("code_check_status") in ("OK_UP_TO_DATE", "OK_FAST_FORWARDED")
            and d.get("meeting_document_pipeline_complete") is True
            and d.get("required_stage_failures") == []
            and i.get("status") == "PARTIAL_REVIEW_REQUIRED"
            and i.get("required_failed_stages") == []
            and c.get("status") == "PARTIAL"
            and type(c.get("projects")) is int and c["projects"] > 0)


def stages(workspace, results, *, industrial_limit=10, skip_collection=False, allow_paid=True):
    ws, out = str(workspace), str(results)
    paid = allow_paid and not skip_collection
    # A source fetch is allowed only within a true operator-initiated
    # collection run, never a --skip-collection historical review.
    council_args = ["gta_council_integrated_manual.py",
                    "--workspace", ws, "--results", out]
    if not skip_collection:
        council_args.append("--fetch-brampton-featured")
        council_args.append("--fetch-brampton-official-gis")
        council_args.append("--fetch-mississauga-pdc")
        council_args.append("--fetch-mississauga-official-gis")
        council_args.append("--fetch-toronto-official-agendas")
        council_args.append("--fetch-toronto-schedule")
        council_args.append("--fetch-toronto-planning-notices")
    base = [
        ("daily_radar", ["gta_total_intelligence_run.py", "--workspace", ws] +
                        ([] if paid else ["--no-paid-ai"]), True),
        ("industrial_equipment", ["gta_industrial_equipment_run.py",
                                  "--workspace", ws, "--limit", str(industrial_limit)], False),
        ("commercial_activation", ["gta_commercial_activation_run.py",
                                   "--workspace", ws], False),
        ("facility_evidence", ["gta_facility_review_run.py",
                               "--workspace", ws, "--results", out], False),
        ("toronto_20_source_research", ["gta_toronto_20_commercial_review.py",
                                       "--out", str(results / "TORONTO_20_COMMERCIAL_REVIEW")], False),
        ("council_agenda_intelligence", council_args, False),
        # Source-backed investment/company/contact discovery has commercial
        # priority over broad optional AI research. Both use the identical
        # V5+legacy ledger; put it first so later general analysis cannot
        # exhaust the shared ceiling before contact research is attempted.
        ("industrial_investment_and_contacts",
         ["gta_investment_contact_daily_bridge.py", "--results", out] +
         (["--paid"] if paid else []), False),
        # Dedicated low-cost publisher-dated investment announcements.
        # Separate original release dates from Radar first-seen timestamps.
        ("official_industrial_announcements",
         ["gta_official_industrial_announcement_monitor.py",
          "--results", out], False),
        # Official agency-wide FedDev fallback, Invest Ontario and company
        # newsrooms: bounded full-article evidence, no paid provider.
        ("industrial_fulltext_news",
         ["gta_industrial_fulltext_discovery.py","--results",out],False),
        # Exhaustively audit up to 40 FedDev agency Atom entries in a
        # separate bounded lane; no shared 18-article discovery starvation.
        ("feddev_all40_evidence",
         ["gta_feddev_all40_audit.py","--results",out,"--limit","40"],False),
        # Preserve the audited 78 recipient projects as an evidence-only watchlist.
        ("feddev_recipient_evidence_import",
         ["gta_feddev_recipient_import.py", "--results", out], False),
        # Consolidate official ERO equipment notices with independently
        # cited industrial investment announcements: offline, zero extra spend.
        ("lifecycle_organization_review",
         ["gta_lifecycle_organization_registry.py", "--results", out, "--directory-live"], False),
        ("company_hiring_and_website_changes",
         ["gta_company_change_daily.py", "--results", out], False),
        ("equipment_commercial_index",
         ["gta_equipment_commercial_daily.py", "--results", out], False),
        # The project harness remains capped and idempotent; its paid requests
        # run AFTER the industrial/contact lane, never in historical review.
        ("ai_harness_adaptive" if paid else "ai_harness_free",
         ["gta_agent_harness.py", "--results", out] +
         (["--paid", "--max-projects", "10"] if paid else []),
         False),
    ]
    if skip_collection:
        # Historical-only review must never fetch live announcement feeds.
        base = [stage for stage in base[1:]
                if stage[0] not in ("official_industrial_announcements",
                                    "industrial_fulltext_news",
                                    "feddev_all40_evidence",
                                    "lifecycle_organization_review",
                                    "company_hiring_and_website_changes")]
    return base


def execute(workspace=None, *, industrial_limit=10, skip_collection=False,
            runner=None, allow_paid=True, package_pilot=False, tavily_enabled=True):
    if not 0 <= int(industrial_limit) <= 10:
        raise ValueError("industrial_limit must be between 0 and 10")
    ws = Path(find_workspace(workspace))
    results = ws / "GTA_RADAR_RESULTS"
    results.mkdir(parents=True, exist_ok=True)
    out = results / "MONDAY_FULL_RADAR"
    logs = out / "LOGS"
    logs.mkdir(parents=True, exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    report = {
        "mode": "MANUAL_COMPLETE_RADAR_REVIEW",
        "started_utc": started,
        "workspace": str(ws),
        "collection_performed": not skip_collection,
        "fresh_collection_verified": False,
        "partial_collection_usable": False,
        "industrial_official_fetch_maximum": industrial_limit,
        "ai_harness_mode": ("FREE_PREFLIGHT" if skip_collection else
                            "ADAPTIVE_RESEARCH_SHARED_BUDGET" if allow_paid else "LOCAL_QWEN_PRIMARY"),
        "paid_ai_enabled": allow_paid and not skip_collection,
        "buyer_verified_by_integration": False,
        "open_supplier_contract_verified_by_integration": False,
        "outreach_performed": False,
        "status": "RUNNING",
        "stages": [],
    }
    try:
        from desktop_update import installed_commit
        report["installed_commit"] = installed_commit(Path(__file__).resolve().parent) or "UNKNOWN"
    except (OSError,ImportError):
        report["installed_commit"] = "UNKNOWN"
    manifest = out / REPORT
    index = out / INDEX

    def save():
        manifest.write_text(json.dumps(report, indent=2), encoding="utf-8")

    def inspect_daily_stage():
        # Include sanitized primary diagnostics in the archived manifest. A
        # previous run's saved JSON must never be presented as today's stage.
        names=(("discovery", "GTA_RADAR_DISCOVERY_RUN_STATUS.json"),
               ("integrated", "GTA_RADAR_INTEGRATED_INTELLIGENCE_STATUS.json"),
               ("collector", "GTA_RADAR_V6_RUN.json"))
        details={}
        threshold=dt.datetime.fromisoformat(started).timestamp()-3
        for key, filename in names:
            path=results / filename
            try:
                if path.stat().st_mtime < threshold:
                    details[key]={"status":"OLDER_SAVED_EVIDENCE_NOT_TODAYS_RUN"}
                    continue
                data=json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(data,dict):
                    raise ValueError("EXPECTED_JSON_OBJECT")
                if key=="discovery":
                    details[key]={k:data.get(k) for k in (
                        "status","completed","collection_exit_code",
                        "collector_status","code_check_status",
                        "meeting_document_pipeline_complete","optional_stage_failures",
                        "required_stage_failures")}
                elif key=="integrated":
                    details[key]={k:data.get(k) for k in (
                        "status","failed_stages","required_failed_stages",
                        "optional_failed_stages","blocked_sources",
                        "combined_records","cities_with_application_candidates_measured")}
                    details[key]["stage_errors"]=[{
                        "stage":str(s.get("stage",""))[:110],
                        "required":bool(s.get("required")),
                        "status":str(s.get("status",""))[:30],
                        "error":str(s.get("error",""))[:250]}
                        for s in data.get("stages",[]) if isinstance(s,dict)
                        and s.get("status") in ("FAILED","BLOCKED")][:35]
                else:
                    details[key]={k:data.get(k) for k in (
                        "status","projects","investigated","queue_stop_reason")}
            except (OSError, ValueError, TypeError) as exc:
                details[key]={"status":"NO_CURRENT_STAGE_DIAGNOSTIC",
                              "error_type":type(exc).__name__}
        return details

    def render():
        tr = "".join(
            "<tr><td>" + html.escape(row["name"]) +
            "</td><td>" + html.escape(row["status"]) +
            "</td><td>" + html.escape(str(row.get("exit_code", ""))) +
            "</td><td>" + html.escape(row["log"]) + "</td></tr>"
            for row in report["stages"]
        )
        index.write_text(
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>GTA Radar manual full run</title>"
            "<style>body{font:15px Arial;margin:2rem;max-width:1100px}"
            "table{border-collapse:collapse;width:100%}"
            "th,td{padding:9px;border:1px solid #bbb;text-align:left}</style>"
            "</head><body><h1>GTA Radar — Southern Ontario daily intelligence</h1>"
            "<p>Status: <b>" + html.escape(report["status"]) + "</b></p>"
            "<p>Collector: " + ("fresh output required" if not skip_collection else
                                 "SKIPPED; saved evidence may be older") + "</p>"
            "<p>Source events are not verified buyers, openings or available contracts.</p>"
            "<h2>Existing 24-city baseline deliverables</h2>"
            "<p><b>Primary cross-region Top 10:</b> "
            "GTA_RADAR_COMBINED_24_CITY_TOP10.csv (DeepSeek only if all "
            "reviewed candidates pass independent model/source checks).</p>"
            "<p><b>Measured source coverage:</b> "
            "GTA_RADAR_COMBINED_24_CITY_LIVE_SOURCE_READINESS.csv. "
            "The baseline 24 city entries are configured; citywide completeness "
            "remains unverified when an official source is blocked.</p>"
            "<h2>Expanded 31-city research coverage (rights-gated)</h2>"
            "<p><b>Combined research master:</b> "
            "GTA_RADAR_COMBINED_31_CITY_PROJECT_MASTER.csv. "
            "The 31 municipalities are configured, NOT verified as 31 live "
            "application sources. London, Sarnia and Chatham-Kent remain "
            "permission- and evidence-gated; Windsor is retained once.</p>"
            "<p><b>Coverage and restrictions:</b> "
            "GTA_RADAR_COMBINED_31_CITY_COVERAGE.csv and "
            "GTA_RADAR_WESTERN_CORRIDOR_SOURCE_STATUS.json. "
            "Check each city's actual live ID counts before reporting coverage. "
            "No added western research record is automatically a paid AI "
            "candidate, verified buyer or available procurement.</p>"
            "<p><b>31-city stage result:</b> " + html.escape(str(
                report.get("western_31_city_corridor", {}).get("status",
                           "NOT_RUN"))) + "</p>"
            "<p><a href='../GTA_RADAR_UNIFIED_MUNICIPAL_CITY_AUDIT.csv'>"
            "Daily municipal activity and source access</a>. "
            "See which cities changed, which returned unchanged records, "
            "and which source attempts failed.</p>"
            "<p><a href='../GTA_RADAR_PROJECT_LIFECYCLE_50.csv'>Industrial watchlist</a>. "
            "Projects compared with current collected evidence: " + html.escape(str(
                report.get("project_lifecycle_50", {}).get(
                    "projects_compared_against_collected_sources", 0)))
            + ". Paid lifecycle reviews today: " + html.escape(str(
                report.get("project_lifecycle_50", {}).get("ai_reviewed_today", 0))) + ".</p>"
            "<p><a href='../GTA_RADAR_FRESH_EVIDENCE_WORKLIST.csv'>Five-day evidence worklist</a>. "
            "Records awaiting source or reviewer checks are held for research.</p>"
            "<p><a href='../GTA_RADAR_PUBLIC_PROCUREMENT_FIVE_DAY.csv'>Five-day public tender review</a> · "
            "<a href='../GTA_RADAR_PUBLIC_PROCUREMENT.csv'>Open bid snapshots and recent awards</a> · "
            "<a href='../GTA_RADAR_UTILITY_MILESTONES.csv'>Utility milestones</a>.</p>"
            "<p><b>DeepSeek outcome:</b> " + html.escape(str(
                report.get("ai_top10_preselection", {}).get("status", "NOT_RUN")))
            + " (candidate count " + html.escape(str(
                report.get("ai_top10_preselection", {}).get("candidate_count", 0)))
            + ", reviewed " + html.escape(str(
                report.get("ai_top10_preselection", {}).get("reviewed_count", 0)))
            + ").</p>"
            + ("<p><a href='../GTA_RADAR_PACKAGE_PILOT.csv'>Equipment and HVAC pilot</a> · "
               "<a href='../GTA_RADAR_PACKAGE_PILOT_CHANGES.csv'>Pilot changes</a>.</p>"
               if package_pilot else "") +
            "<table><tr><th>Stage</th><th>Status</th><th>Exit</th><th>Log</th></tr>"
            + tr + "</table>"
            "<p>Review the individual pilot CSV/HTML reports under GTA_RADAR_RESULTS."
            " AI research may run within the pre-existing shared local budget guard, "
            "but local reservations are not proof of provider charges. "
            "No automated outreach or scheduling.</p>"
            "</body></html>", encoding="utf-8"
        )

    save()
    run = runner or subprocess.run
    run_threshold = dt.datetime.fromisoformat(started).timestamp() - 3
    deferred_harness = None

    def run_stage(name, cmd, log, critical):
        try:
            with log.open("w", encoding="utf-8") as stream:
                result = run(cmd, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
            exit_code = result.returncode
            failure = ""
        except (OSError, ValueError) as exc:
            exit_code = 125
            failure = type(exc).__name__ + ": " + str(exc)[:200]
            log.write_text(failure, encoding="utf-8")
        row = {
            "name": name, "status": "PASSED" if exit_code == 0 else "FAILED",
            "exit_code": exit_code, "critical": critical,
            "log": str(log),
        }
        if failure:
            row["error"] = failure
        report["stages"].append(row)
        return row

    def inspect_harness():
        # Exit code 0 is not evidence that DeepSeek ran or was billed.
        # The harness's own manifest explicitly reports attempts and
        # model results; never equate ledger holds with API charges.
        ai_manifest = results / "AGENT_HARNESS_REVIEW" / "AI_HARNESS_STATUS.json"
        try:
            data = json.loads(ai_manifest.read_text(encoding="utf-8"))
            report["ai_harness_diagnostics"] = {
                "status": data.get("status", "UNKNOWN"),
                "mode": data.get("mode", "UNKNOWN"),
                "research_attempts": data.get("executor", {}).get("attempted", 0),
                "research_completed": data.get("executor", {}).get("completed", 0),
                "model_calls_billed_verified": False,
                "local_guard_used_or_held_usd_not_billing": data.get(
                    "executor", {}).get("budget_used_or_held_usd"),
            }
        except (OSError, ValueError, TypeError) as exc:
            report["ai_harness_diagnostics"] = {
                "status": "HARNESS_REPORT_MISSING_OR_UNREADABLE",
                "error_type": type(exc).__name__,
            }

    for name, args, critical in stages(
            ws, results, industrial_limit=industrial_limit,
            skip_collection=skip_collection, allow_paid=allow_paid):
        log = logs / (name + ".log")
        cmd = [sys.executable, str(ROOT / args[0]), *args[1:]]
        # The independent, zero-paid official announcement and FedDev lanes
        # fetch their own dated source evidence. A municipal failure is not
        # a dependency of these lanes. Historical replay excludes them in
        # stages(); their own source and freshness checks remain mandatory.
        if name == "industrial_investment_and_contacts" and not report["fresh_collection_verified"]:
            # Paid contact discovery may not run on partial or stale evidence.
            # A recoverable partial run can execute the no-spend preflight.
            cmd = [arg for arg in cmd if arg != "--paid"]
        if (name == "industrial_investment_and_contacts" and
                not skip_collection and not report["fresh_collection_verified"]
                and not report["partial_collection_usable"]):
            log.write_text("SKIPPED_NO_FRESH_COLLECTION; NO_SPEND\n",
                           encoding="utf-8")
            report["stages"].append({
                "name": name, "status": "SKIPPED_NO_FRESH_COLLECTION",
                "exit_code": None, "critical": False,
                "log": str(log)})
            report["investment_contact_diagnostics"] = {
                "status": "SKIPPED_NO_FRESH_COLLECTION",
                "paid_calls": 0, "verified_buyers": 0,
                "outreach_authorized": False}
            save()
            continue
        if name == "ai_harness_adaptive" and runner is None:
            deferred_harness = (name, cmd, log, critical)
            continue

        row = run_stage(name, cmd, log, critical)
        exit_code = row["exit_code"]
        if name == "company_hiring_and_website_changes" and runner is None:
            company_file = results / "GTA_RADAR_COMPANY_CHANGE_STATUS.json"
            try:
                if company_file.stat().st_mtime < run_threshold:
                    raise ValueError("STALE_COMPANY_STATUS")
                company = json.loads(company_file.read_text(encoding="utf-8"))
                report["company_change_diagnostics"] = {
                    k: company.get(k) for k in (
                        "status", "registered_employers", "registered_sources",
                        "verified_employers", "source_status_counts", "signal_count",
                        "cross_lane_candidate_count", "publication", "paid_ai")
                }
                # An intentionally unconfigured pilot is a source hold, not a
                # municipal collector failure. Keep genuine fetch/parser
                # failures as FAILED and never imply successful live coverage.
                if (exit_code == 2 and company.get("status") == "NO_VERIFIED_SOURCES"
                        and company.get("registered_sources") == 0
                        and company.get("verified_employers") == 0):
                    row["status"] = "SKIPPED_NO_APPROVED_COMPANY_SOURCES"
            except (OSError, ValueError, TypeError, AttributeError) as exc:
                report["company_change_diagnostics"] = {
                    "status": "COMPANY_STATUS_UNAVAILABLE",
                    "error_type": type(exc).__name__}
        if name == "council_agenda_intelligence":
            council_file = results / "COUNCIL_INTELLIGENCE_REVIEW" / "COUNCIL_INTEGRATED_REVIEW_STATUS.json"
            try:
                if council_file.stat().st_mtime < dt.datetime.fromisoformat(started).timestamp() - 3:
                    raise ValueError("OLDER_COUNCIL_EVIDENCE_NOT_TODAY")
                council_data = json.loads(council_file.read_text(encoding="utf-8"))
                report["council_review_diagnostics"] = {
                    key: council_data.get(key) for key in (
                        "status", "documents_considered", "documents_parsed",
                        "source_documents_missing", "source_documents_failed",
                        "source_documents_held", "source_manifest_status",
                        "agenda_to_application_permit_chains_verified",
                        "publisher_first_publications_verified", "paid_ai_usd")
                }
                report["council_review_diagnostics"]["index"] = council_data.get("official_index_audit", {})
                report["council_review_diagnostics"]["brampton_featured"] = council_data.get(
                    "brampton_featured_public_applications", {})
                report["council_review_diagnostics"]["brampton_official_gis_planning"] = council_data.get(
                    "brampton_official_gis_planning", {})
                report["council_review_diagnostics"]["brampton_gis_existing_radar_reconciliation"] = council_data.get(
                    "brampton_gis_existing_radar_reconciliation", {})
                report["council_review_diagnostics"]["mississauga_discovered_pdc"] = council_data.get(
                    "mississauga_discovered_pdc", {})
                report["council_review_diagnostics"]["toronto_exact_agenda_retrieval"] = council_data.get(
                    "toronto_exact_agenda_retrieval", {})
                report["council_review_diagnostics"]["toronto_official_meeting_schedule"] = council_data.get(
                    "toronto_official_meeting_schedule", {})
                report["council_review_diagnostics"]["toronto_schedule_to_agenda_item_link"] = council_data.get(
                    "toronto_schedule_to_agenda_item_link", {})
                report["council_review_diagnostics"]["toronto_official_planning_notices"] = council_data.get(
                    "toronto_official_planning_notices", {})
                report["council_review_diagnostics"]["mississauga_match"] = {
                    key: council_data.get("mississauga_20_case_comparison", {}).get(key)
                    for key in ("cases_reviewed", "missing_case_count",
                                "three_source_identity_review_candidates",
                                "early_detection_advantage_proven")
                }
            except (OSError, ValueError, TypeError, KeyError) as exc:
                report["council_review_diagnostics"] = {
                    "status": "NO_CURRENT_COUNCIL_STAGE_DIAGNOSTIC",
                    "error_type": type(exc).__name__
                }
        if name == "council_agenda_intelligence" and not skip_collection:
            # The AI shortlist assessor executes BEFORE the larger project
            # research harness, while the seven-stage collection remains
            # unchanged. One shared ledger and the same cross-process lock
            # guard all model requests. Never claim a model hypothesis is a
            # verified buyer, open contract or first-publication date.
            if not allow_paid:
                report["ai_top10_preselection"] = {"status": "PAID_AI_DISABLED"}
            elif runner is None and report.get("fresh_collection_verified"):
                # The paid run is moved AFTER the eight regional collectors
                # and canonical 24-city dedup. No duplicate core-only spend.
                report["ai_top10_preselection"] = {
                    "status": "DEFERRED_TO_COMBINED_24_CITY_DEEPSEEK_STAGE",
                    "paid_model_calls": 0,
                    "verified_buyers": 0, "applies_to_top10": False,
                }
            elif report.get("fresh_collection_verified"):
                try:
                    from gta_ai_top10_reranker import run as run_ai_preselection
                    pre = run_ai_preselection(results, paid=True)
                    report["ai_top10_preselection"] = {
                        "status": pre["status"],
                        "candidate_count": pre["candidate_count"],
                        "reviewed_count": pre["reviewed_count"],
                        "paid_model_calls": pre["paid_model_calls"],
                        "source_snapshot_only": True,
                        "applies_to_top10": pre.get("applies_to_top10", False),
                        "verified_buyers": 0,
                        "verified_supplier_contracts": 0,
                    }
                except (OSError, ValueError, TypeError, ImportError, RuntimeError) as exc:
                    report["ai_top10_preselection"] = {
                        "status": "SAFE_FALLBACK_DETERMINISTIC_ONLY",
                        "error_type": type(exc).__name__,
                        "verified_buyers": 0,
                    }
            else:
                report["ai_top10_preselection"] = {
                    "status": "SKIPPED_NO_FRESH_COLLECTION"}
        if name in ("ai_harness_adaptive", "ai_harness_free"):
            inspect_harness()
        if name == "industrial_investment_and_contacts":
            bridge_path = (results / "GTA_RADAR_INVESTMENT_CONTACT_BRIDGE" /
                           "INVESTMENT_CONTACT_INTEGRATION_STATUS.json")
            try:
                if bridge_path.stat().st_mtime < (
                        dt.datetime.fromisoformat(started).timestamp() - 3):
                    raise ValueError("OLDER_INVESTMENT_BRIDGE_REPORT")
                info = json.loads(bridge_path.read_text(encoding="utf-8"))
                report["investment_contact_diagnostics"] = {
                    "status": info.get("status", "UNKNOWN"),
                    "project": info.get("project", "UNKNOWN"),
                    "discovery": info.get("discovery", {}),
                    "qualification": info.get("qualification", {}),
                    "contacts": info.get("contacts", {}),
                    "buyer_verified": False,
                    "open_supplier_contract_verified": False,
                    "outreach_authorized": False,
                }
            except (OSError, ValueError, TypeError) as exc:
                report["investment_contact_diagnostics"] = {
                    "status": "NO_CURRENT_INVESTMENT_CONTACT_REPORT",
                    "error_type": type(exc).__name__}
        if name == "daily_radar":
            # Discovery itself refuses missing/stale daily output. Its success
            # does not mean evidence/commercial gates have been satisfied.
            report["fresh_collection_verified"] = exit_code == 0
            report["daily_radar_diagnostics"] = inspect_daily_stage()
            report["partial_collection_usable"] = partial_collection_usable(exit_code, report["daily_radar_diagnostics"])
        save()
        print(name + ": " + row["status"] + " | " + str(log), flush=True)


    # New source quality: municipal application details were previously lost
    # behind the Mississauga index's 30-row history and blocked ArcGIS feeds.
    # Only the user's actual run may fetch source pages; injected test runners
    # and historical replays perform NO network access.
    if not skip_collection and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")) and runner is None:
        try:
            from gta_mississauga_detail_recovery import run as get_mississauga_details
            details = get_mississauga_details(results)
            report["mississauga_official_detail_recovery"] = {
                key: details.get(key) for key in (
                    "status", "eligible_index_application_links",
                    "pages_attempted", "pages_collected", "pages_with_posted_date",
                    "pages_with_named_applicant", "pages_with_planner_email",
                    "changed_detail_pages_not_new_projects", "page_failures",
                    "archived_refusal_notices_verified", "archived_refusal_notices",
                    "publisher_first_construction_disclosures_verified",
                    "buyers_verified")}
        except (OSError, ValueError, TypeError, RuntimeError, ImportError) as exc:
            report["mississauga_official_detail_recovery"] = {
                "status": "MISSISSAUGA_DETAIL_SOURCE_HELD",
                "error_type": type(exc).__name__,
                "new_project_publications_verified": 0, "buyers_verified": 0}
    else:
        report["mississauga_official_detail_recovery"] = {
            "status": "NOT_RUN_HISTORICAL_OR_INJECTED_RUN"}

    # The usual collection truth is assembled during daily_radar, BEFORE the
    # other municipal council/GIS collectors run. Refresh it after those
    # independent stages so a successful HTML source cannot hide later GIS
    # access failures. Read-only with respect to the persistent source ledgers.
    if not skip_collection and runner is None:
        try:
            from gta_collection_truth import build as rebuild_collection_truth
            from gta_city_coverage_report import build as rebuild_city_coverage
            from gta_municipal_recovery_scorecard import build as rebuild_recovery
            from gta_cross_collector_health import build as build_cross_health

            def source_status(name):
                path = results / name
                if not path.is_file():
                    return {}
                value = json.loads(path.read_text(encoding="utf-8"))
                return value if isinstance(value, dict) else {}

            collection = rebuild_collection_truth(results)
            rebuild_city_coverage(results,
                source_status("GTA_RADAR_EARLY_APPLICATION_SOURCE_STATUS.json"),
                source_status("GTA_RADAR_STRUCTURED_APPLICATION_SOURCE_STATUS.json"),
                source_status("GTA_RADAR_ADDITIONAL_CITY_GIS_STATUS.json"),
                source_status("GTA_RADAR_MARKHAM_CIRCULATION_STATUS.json"),
                municipal=source_status("GTA_RADAR_MUNICIPAL_PROJECT_FEED_STATUS.json"),
                toronto_csv=source_status("GTA_RADAR_TORONTO_OPEN_DATA_STATUS.json"),
                guelph_gis=source_status("GTA_RADAR_GUELPH_GIS_STATUS.json"),
                five_city=source_status("GTA_RADAR_FIVE_CITY_RECOVERY_STATUS.json"))
            health = build_cross_health(results)
            rebuild_recovery(results)
            report["post_council_collector_truth"] = {
                "status": "ALL_COLLECTOR_STATUSES_RECONCILED",
                "unique_application_files": collection.get("unique_application_files", 0),
                "cities_with_any_failed_source": health["cities_with_any_failed_source"],
                "verified_citywide_complete_coverage": 0,
                "paid_calls": 0}
        except (OSError, ValueError, TypeError, RuntimeError, ImportError,
                KeyError, csv.Error) as exc:
            report["post_council_collector_truth"] = {
                "status": "RECONCILIATION_HELD_USE_INDIVIDUAL_SOURCE_STATUS",
                "error_type": type(exc).__name__,
                "verified_citywide_complete_coverage": 0}
    else:
        report["post_council_collector_truth"] = {
            "status": "NOT_RUN_HISTORICAL_OR_INJECTED_RUN"}

    # Experimental expansion pilots are separate from the sixteen-city
    # measured core. Run once AFTER the daily GGH and next-four index stages.
    # Historical replay and injected CI runners must not make web requests.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_three_city_evidence_pilots import run as run_three_city
            exp = run_three_city(results)
            report["experimental_three_city_evidence"] = {
                "status": exp["status"],
                "candidate_rows": exp["candidate_rows"],
                "changed_source_rows_not_new_project_proof": exp[
                    "changed_source_rows_not_new_project_proof"],
                "original_publisher_first_disclosures_verified": 0,
                "verified_project_buyers": 0,
                "verified_open_supplier_packages": 0,
                "municipalities_added_to_verified_16_city_count": 0,
                "sources": exp["sources"],
                "output": str(results / "GTA_RADAR_THREE_CITY_EVIDENCE_CANDIDATES.csv"),
                "paid_calls": 0,
            }
        except (OSError, ValueError, TypeError, RuntimeError, ImportError) as exc:
            report["experimental_three_city_evidence"] = {
                "status": "EXPERIMENTAL_SOURCE_PILOT_HELD",
                "error_type": type(exc).__name__,
                "municipalities_added_to_verified_16_city_count": 0,
                "verified_project_buyers": 0,
                "paid_calls": 0,
            }
    else:
        report["experimental_three_city_evidence"] = {
            "status": "NOT_RUN_HISTORICAL_INJECTED_OR_NO_FRESH_COLLECTION",
            "municipalities_added_to_verified_16_city_count": 0}

    # Owner-approved northern MAJOR-city source pilot. Keep it separate from
    # the original sixteen-city coverage denominator and prior GGH Barrie
    # baseline. Run ONLY in a real manual collection; injected CI/historical
    # reviews must not unexpectedly fetch external websites.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_northern_major_cities import run as northern_city_review
            north = northern_city_review(results)
            report["northern_major_city_sources"] = {
                "status": north["status"],
                "total_evidence_records": north["total_evidence_records"],
                "source_changed_not_new_publications": north["source_changed_not_new_publications"],
                "source_details": north["source_details"],
                "new_cities_added_to_core_16": 0,
                "buyers_verified": 0,
                "first_project_publications_verified": 0,
                "open_procurement_verified": 0,
                "paid_ai_calls": 0,
                "output": str(results / "GTA_RADAR_NORTHERN_MAJOR_CITY_EVIDENCE.csv"),
            }
        except (OSError, ValueError, TypeError, RuntimeError, ImportError) as exc:
            report["northern_major_city_sources"] = {
                "status": "NORTHERN_MAJOR_CITY_SOURCE_HELD",
                "error_type": type(exc).__name__,
                "new_cities_added_to_core_16": 0,
                "buyers_verified": 0, "paid_ai_calls": 0,
            }
    else:
        report["northern_major_city_sources"] = {
            "status":"NOT_RUN_HISTORICAL_INJECTED_OR_NO_COLLECTION",
            "new_cities_added_to_core_16":0,
        }

    # The raw Barrie permit feed is thousands of mostly historical records.
    # Make a narrow commercial research queue without promoting permits or
    # applicant/agent source claims to buyer-ready leads. No network/AI.
    if not skip_collection and runner is None:
        try:
            from gta_northern_commercial_research import run as northern_research
            review_north = northern_research(results)
            report["northern_commercial_research_quality"] = {
                "status": review_north["status"],
                "private_research_worklist_rows": review_north[
                    "private_research_worklist_rows"],
                "historical_issued_permits_excluded_from_early_research":
                    review_north["historical_issued_permits_excluded_from_early_research"],
                "verified_buyers": 0,
                "new_paid_ai_calls": 0,
            }
        except (OSError, ValueError, TypeError, RuntimeError, ImportError) as exc:
            report["northern_commercial_research_quality"] = {
                "status": "NORTH_RESEARCH_QUALITY_HELD",
                "error_type": type(exc).__name__,
                "verified_buyers": 0, "new_paid_ai_calls": 0,
            }
    else:
        report["northern_commercial_research_quality"] = {
            "status": "NOT_RUN_HISTORICAL_OR_TEST_INJECTED"}

    # Four NEW municipalities run automatically, independently, after the
    # established 24-city collection and before the combined paid model.
    # Robots/HTTP/terms blocks are counted, not bypassed or treated as live.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_four_city_live_daily import run as run_four_live
            four = run_four_live(results)
            report["added_four_live_source_collection"] = {
                "status":four["status"],
                "live_cities":four["cities_with_live_application_ids"],
                "application_id_rows":four["four_city_live_application_rows"],
                "by_city":four["city_status"],
                "verified_citywide_complete":False,
            }
        except (OSError,ValueError,TypeError,RuntimeError,ImportError) as exc:
            report["added_four_live_source_collection"] = {
                "status":"FOUR_CITY_COLLECTOR_FAILED",
                "error_type":type(exc).__name__, "live_cities":0}
    else:
        report["added_four_live_source_collection"] = {
            "status":"NOT_RUN_HISTORICAL_OR_INJECTED_RUN", "live_cities":0}

    # Prefer independently published legal alternative data rather than
    # repeatedly hitting restricted municipal GIS endpoints. Failures are
    # visible per city and cannot replace the original 24-city archive.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_approved_alternative_feeds import run as alternative_feeds
            alt=alternative_feeds(results)
            report["official_alternative_source_recovery"]={
                "status":alt["status"],"cities":alt["cities"],
                "records":alt["records_current_run"],
                "verified_buyers":0}
        except (OSError,ValueError,TypeError,ImportError) as exc:
            report["official_alternative_source_recovery"]={
                "status":"ALTERNATIVE_SOURCE_RECOVERY_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["official_alternative_source_recovery"]={
            "status":"NOT_RUN_HISTORICAL_REVIEW"}

    # Licensed regional open-data recovery: one York Region data set for
    # Vaughan, Markham and Richmond Hill, plus Hamilton's published GIS.
    # These are independent optional source lanes, not attempts to bypass
    # any blocked municipal source or claims of full local coverage.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_york_hamilton_open_data import run as recover_regional
            recovery=recover_regional(results)
            report["york_hamilton_official_open_data"]={
                "status":recovery["status"],
                "source_status":recovery["source_status"],
                "records_by_city":recovery["records_by_city"],
                "observations":recovery["observations"],
                "verified_citywide_complete":False,
            }
        except (OSError,ValueError,TypeError,ImportError) as exc:
            report["york_hamilton_official_open_data"]={
                "status":"OPEN_DATA_RECOVERY_FAILED",
                "error_type":type(exc).__name__,
            }
    else:
        report["york_hamilton_official_open_data"]={
            "status":"NOT_RUN_HISTORICAL_OR_INJECTED_RUN"}

    # Brampton's official published open-data planning layers 9/10/11 and
    # Mississauga's separate 2026 site-plan dataset are independent recovery
    # lanes. Licence/publisher robots failures remain explicit, not bypassed.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_brampton_mississauga_open_data import run as recover_peel
            peel=recover_peel(results)
            report["peel_official_open_data_recovery"]={
                "status":peel["status"],
                "source_status":peel["source_status"],
                "by_city":peel["by_city"],
                "unique_application_files":peel["unique_application_files"],
                "citywide_coverage_verified":False,
                "mississauga_custom_licence_reuse_authorized":False}
        except (OSError,ValueError,TypeError,ImportError) as exc:
            report["peel_official_open_data_recovery"]={
                "status":"PEEL_ALTERNATIVE_RECOVERY_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["peel_official_open_data_recovery"]={
            "status":"NOT_RUN_HISTORICAL_OR_INJECTED_RUN"}

    # Independent authorized St. Catharines permit feed and Oakville's
    # official civic publications / trust-store diagnostics. Does not
    # substitute permits for new applications or pretend eSCRIBE was opened.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_stc_oak_official_recovery import run as recover_stc_oak
            recovery=recover_stc_oak(results)
            report["stc_oak_official_source_recovery"]={
                "status":recovery["status"],
                "sources":recovery["sources"],
                "stc_permit_ids":recovery["stc_permit_ids"],
                "oakville_linked_official_pages":
                    recovery["oakville_official_links_unverified_as_agendas"],
                "oakville_actual_agendas_retrieved":0,
                "verified_buyers":0,"paid_ai_calls":0}
        except (OSError,ValueError,TypeError,ImportError) as exc:
            report["stc_oak_official_source_recovery"]={
                "status":"STC_OAK_RECOVERY_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["stc_oak_official_source_recovery"]={
            "status":"NOT_RUN_HISTORICAL_OR_INJECTED_RUN"}

    # Official published planning notices, more timely than St Catharines
    # historical permits and independent of blocked Oakville eSCRIBE.
    # Source evidence remains research-only until publisher reuse verified.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_stc_oak_planning_notices import run as run_official_notices
            notices=run_official_notices(results)
            report["stc_oak_official_planning_notices"]={
                "status":notices["status"],
                "source_status":notices["source_status"],
                "validated_official_file_records":
                    notices["validated_official_file_records"],
                "commercially_cleared":0,
                "true_council_agendas_retrieved":0}
        except (OSError,ValueError,TypeError,ImportError) as exc:
            report["stc_oak_official_planning_notices"]={
                "status":"PLANNING_NOTICE_RECOVERY_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["stc_oak_official_planning_notices"]={
            "status":"NOT_RUN_HISTORICAL_OR_INJECTED_RUN"}

    # Canonical deliverable: ONE combined 16-core + 8-regional city research
    # universe. The individual collectors already ran above (and in daily_radar)
    # but were previously NOT joined, so the final Top 10 excluded regions.
    # This post-collection join is deterministic, offline and no added AI spend.
    if not skip_collection and runner is None and (report.get("fresh_collection_verified") or report.get("partial_collection_usable")):
        try:
            from gta_24_city_combined import run as build_24_city
            together = build_24_city(results)
            report["combined_24_city_collection"] = {
                "status": together["status"],
                "configured_city_count": together["configured_city_count"],
                "core_city_count": together["core_city_count"],
                "expansion_city_count": together["expansion_city_count"],
                "municipalities_with_application_files":
                    together["municipalities_with_application_files"],
                "unique_application_files": together[
                    "unique_application_files_in_combined_master"],
                "historical_permits_separate": together[
                    "historical_permit_records_separate_from_applications"],
                "project_only_signals": together[
                    "project_only_signals_not_applications"],
                "combined_commercial_research_candidates": together[
                    "combined_commercial_research_candidates"],
                "combined_top10_count": together[
                    "combined_research_top10_count"],
                "combined_top10_cities": together["top10_cities"],
                "all_citywide_coverage_verified": False,
                "verified_new_publications": 0, "verified_buyers": 0,
                "verified_open_supplier_contracts": 0,
                "additional_paid_ai_calls": 0,
                "upstream_deepseek_did_not_review_expansion_cities": True,
                "outputs": together["outputs"],
            }
            print("COMBINED CITY UNIVERSE: 16 original + 8 expansion = 24 "
                  "configured (not 24 verified-citywide), "
                  + str(together["unique_application_files_in_combined_master"])
                  + " joined application files; "
                  + str(together["combined_research_top10_count"])
                  + " research-only Top 10 entries.", flush=True)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError,
                ImportError, csv.Error) as exc:
            report["combined_24_city_collection"] = {
                "status": "COMBINED_24_CITY_INTEGRATION_FAILED",
                "error_type": type(exc).__name__,
                "message": str(exc)[:180],
                "buyer_verified": False,
                "additional_paid_ai_calls": 0,
            }
            print("COMBINED 24-CITY INTEGRATION FAILED: "
                  + type(exc).__name__ + ":" + str(exc)[:150], flush=True)
    else:
        report["combined_24_city_collection"] = {
            "status": "NOT_RUN_HISTORICAL_OR_INJECTED_RUN",
        }

    # Always materialize 28-city research outputs with the source readiness
    # for all four new cities, even where their permitted feeds are blocked.
    # The original 24-city master and all previous work stay untouched.
    if (not skip_collection and runner is None and
            report.get("combined_24_city_collection",{}).get("status")==
                "COMBINED_16_PLUS_8_RESEARCH_ONLY_NOT_CUSTOMER_RELEASE"):
        try:
            from gta_28_city_combined import run as build_28_city
            combined28=build_28_city(results)
            report["combined_28_city_collection"]={
                "status":combined28["status"],
                "configured_city_count":combined28["configured_city_count"],
                "added_cities_live":combined28["added_cities_with_live_application_ids"],
                "added_application_rows":combined28["all_four_added_city_source_rows"],
                "added_city_source_health":combined28["added_cities_source_health"],
                "combined_master_rows":combined28["combined_master_rows"],
                "combined_research_candidates":combined28["combined_research_candidates"],
                "regional_open_data_rows_joined":combined28["regional_open_data_rows_joined"],
                "regional_open_data_by_city":combined28["regional_open_data_by_city"],
                "verified_citywide_complete":False,
            }
        except (OSError,ValueError,TypeError,KeyError,ImportError) as exc:
            report["combined_28_city_collection"]={
                "status":"COMBINED_28_CITY_INTEGRATION_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["combined_28_city_collection"]={
            "status":"NOT_RUN_24_CITY_SOURCE_UNAVAILABLE_OR_HISTORICAL"}

    # WESTERN CORRIDOR, 28 existing + London/Sarnia/Chatham-Kent.
    # Windsor already participates in the existing four-city collector.
    # Newly researched municipal websites have licence/robots restrictions:
    # never auto-scrape them. Only independently publisher-authorized,
    # provenance-backed exports can add exact project records. This remains
    # a source-audit/research universe until real live acceptance is proven.
    if (not skip_collection and runner is None and
            report.get("combined_28_city_collection",{}).get("status")==
                "COMBINED_28_CITY_RESEARCH_ONLY_LIVE_SOURCE_GATED"):
        try:
            from gta_western_corridor_source_audit import run as west_audit
            from gta_western_31_city_combined import run as west_join
            corridor=west_audit(results)
            joined=west_join(results)
            report["western_31_city_corridor"]={
                "status":joined["status"],
                "configured_city_count":31,
                "new_city_source_status":joined["new_city_source_status"],
                "authorized_imported_new_city_rows":
                    joined["authorized_imported_new_city_rows"],
                "windsor_source_status":
                    joined["windsor_existing_live_source_status"],
                "commercial_ai_scope":joined["commercial_ai_scope"],
                "new_verified_live_cities":0,"verified_buyers":0}
        except (OSError,ValueError,TypeError,ImportError,KeyError) as exc:
            report["western_31_city_corridor"]={
                "status":"WESTERN_31_CITY_INTEGRATION_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["western_31_city_corridor"]={
            "status":"NOT_RUN_WITHOUT_CURRENT_VALID_28_CITY_BASELINE"}

    # Offline quarterly gap comparison of permission-cleared reference exports.
    # No HTTP fetch, AI promotion, or paid calls. Required same-run 31-city master.
    if (not skip_collection and runner is None and
            report.get("western_31_city_corridor", {}).get("status") ==
                "COMBINED_31_CITY_SOURCE_RIGHTS_GATED_RESEARCH"):
        try:
            from gta_quarterly_application_reconciliation import reconcile
            quarter = reconcile(results)
            report["quarterly_31_city_gap_audit"] = {
                "status": quarter["status"],
                "cities_with_reference": quarter["cities_with_reference"],
                "reference_only_review_candidates":
                    quarter["reference_only_review_candidates"],
                "input_exports_rejected": quarter["input_exports_rejected"],
                "commercial_leads_created": 0, "paid_ai_calls": 0}
        except (OSError,ValueError,TypeError,ImportError,KeyError) as exc:
            report["quarterly_31_city_gap_audit"] = {
                "status": "QUARTERLY_31_CITY_RECONCILIATION_FAILED",
                "error_type": type(exc).__name__}
    else:
        report["quarterly_31_city_gap_audit"] = {
            "status": "NOT_RUN_WITHOUT_FRESH_31_CITY_MASTER"}

    # Metadata + explicitly linked public documents for already-collected
    # Toronto planning applications. The official AIC feature layer has
    # NO attachments; policy-blocked AIC HTML cannot be bypassed.
    if (not skip_collection and runner is None and
            report.get("combined_24_city_collection",{}).get("status")==
                "COMBINED_16_PLUS_8_RESEARCH_ONLY_NOT_CUSTOMER_RELEASE"):
        try:
            from gta_toronto_aic_enrichment import run as enrich_toronto_aic
            toronto_aic=enrich_toronto_aic(results)
            report["toronto_aic_project_enrichment"]={
                "status":toronto_aic["status"],
                "source_projects":toronto_aic["candidate_application_ids"],
                "exact_aic_matches":toronto_aic["exact_aic_matches"],
                "official_document_links_indexed_not_downloaded":
                    toronto_aic["official_document_links_indexed_not_downloaded"],
                "metadata_source_blocks_or_misses":
                    toronto_aic["unmatched_or_failed_source_count"],
                "aic_page_blocks":toronto_aic["records_with_aic_page_blocked"],
                "buyers_verified":0,"paid_ai_calls":0,
            }
        except (OSError,ValueError,TypeError,ImportError,KeyError) as exc:
            report["toronto_aic_project_enrichment"]={
                "status":"AIC_ENRICHMENT_FAILED",
                "error_type":type(exc).__name__}
    else:
        report["toronto_aic_project_enrichment"]={
            "status":"NOT_RUN_HISTORICAL_OR_MISSING_CURRENT_CKAN"}

    # Real per-source evidence is different from a configured city count.
    # Audit all 24 cities even when a source is blocked or produces only
    # an index page. The combined master can preserve historical files
    # without claiming those files were newly fetched or published today.
    if (not skip_collection and runner is None and
            report.get("combined_24_city_collection", {}).get("status") ==
            "COMBINED_16_PLUS_8_RESEARCH_ONLY_NOT_CUSTOMER_RELEASE"):
        try:
            from gta_24_city_source_readiness import run as check_city_readiness
            audit24 = check_city_readiness(results)
            report["combined_24_city_source_readiness"] = {
                "status": audit24["status"],
                "configured_cities": audit24["configured_cities"],
                "cities_with_reported_live_application_source_rows": audit24[
                    "cities_with_reported_live_application_source_rows"],
                "cities_with_failed_or_blocked_source_lanes": audit24[
                    "cities_with_failed_or_blocked_source_lanes"],
                "cities_without_live_application_source_rows": audit24[
                    "cities_without_live_application_source_rows"],
                "blocked_city_names": audit24["blocked_city_names"],
                "citywide_complete_coverage_verified": 0,
                "report": str(results / "GTA_RADAR_COMBINED_24_CITY_LIVE_SOURCE_READINESS.csv"),
                "paid_calls": 0,
            }
            print("24-CITY SOURCE READINESS: live application source rows in "
                  + str(audit24["cities_with_reported_live_application_source_rows"])
                  + "/24 cities; blocked/failed sources in "
                  + str(audit24["cities_with_failed_or_blocked_source_lanes"])
                  + " cities; verified citywide complete: 0/24.", flush=True)
        except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
            report["combined_24_city_source_readiness"] = {
                "status":"24_CITY_SOURCE_READINESS_AUDIT_FAILED",
                "error_type":type(exc).__name__,
                "citywide_complete_coverage_verified":0,
            }
    else:
        report["combined_24_city_source_readiness"] = {
            "status":"NOT_RUN_COMBINED_COLLECTION_UNAVAILABLE_OR_HISTORICAL"}

    # These source collectors are independent of the main municipal run.
    # Only the operator's live run may fetch. No model or publishing call.
    if not skip_collection and runner is None:
        from gta_public_procurement import run as collect_public_procurement
        from gta_utility_milestones import run as collect_utility_milestones
        for name, collect in (
            ("public_procurement", collect_public_procurement),
            ("utility_milestones", collect_utility_milestones),
        ):
            try:
                report[name] = collect(results)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                report[name] = {"status": "COLLECTION_FAILED", "error_type": type(exc).__name__}
        save()

    # Independent official sources may still have usable current evidence
    # after a hard municipal failure. Only admit files written in this run.
    if not skip_collection and runner is None:
        try:
            from gta_unified_municipal_daily import run as run_municipal_changes
            from gta_freshness_first_daily_selection import run as run_fresh
            from gta_five_day_all_ai_queue import prepare as prepare_all_ai
            from gta_execute_ai_project_research import execute as investigate_all
            municipal_usable=report["fresh_collection_verified"] or report["partial_collection_usable"]
            daily_changes=run_municipal_changes(results, not_before=run_threshold) if municipal_usable else {"status":"HELD_MUNICIPAL_COLLECTION_NOT_USABLE"}
            fresh_status=run_fresh(results, not_before=run_threshold, include_municipal=municipal_usable)
            all_ai=prepare_all_ai(results)
            report["freshness_first_daily_selection"]=fresh_status
            report["unified_municipal_daily_changes"]=daily_changes
            report["all_five_day_ai_research"]={
                "status":all_ai["status"],
                "input_rows":all_ai["counts"].get("all_five_day_rows",0),
                "eligible_rows":all_ai["eligible_for_source_backed_ai"],
                "held_rows":all_ai["held_with_specific_reason"],
                "source_cities":all_ai["cities_with_eligible_records"],
                "ai_queue_file":str(results/"GTA_RADAR_FIVE_DAY_ALL_AI_CANDIDATES.csv"),
                "outreach_authorized":False,
            }
            if allow_paid and report["fresh_collection_verified"] and all_ai["eligible_for_source_backed_ai"]>0:
                ai_result=investigate_all(
                    results/"GTA_RADAR_FIVE_DAY_ALL_AI_CANDIDATES.csv",
                    results,results/"FRESH_AI_INVESTIGATIONS",
                    paid=True,max_projects=all_ai["eligible_for_source_backed_ai"])
                report["all_five_day_ai_research"].update({
                    "investigation_status":ai_result["status"],
                    "ai_attempted":ai_result["attempted"],
                    "ai_completed_review_only":ai_result["completed"],
                    "shared_budget_remaining_usd":ai_result.get("budget_remaining_usd"),
                    "verified_buyers":0,"verified_open_supplier_packages":0,
                })
            else:
                report["all_five_day_ai_research"].update({
                    "investigation_status":("NO_SOURCE_QUALIFIED_FRESH_PROJECTS"
                                            if allow_paid else "PAID_AI_DISABLED"),
                    "ai_attempted":0,"ai_completed_review_only":0})
        except (OSError,ValueError,TypeError,KeyError,ImportError,RuntimeError) as exc:
            report["all_five_day_ai_research"]={
                "status":"ALL_FIVE_DAY_AI_RESEARCH_HELD",
                "error_type":type(exc).__name__,
                "ai_completed_review_only":0,
                "verified_buyers":0,"verified_open_supplier_packages":0,
                "outreach_authorized":False}
    else:
        report["all_five_day_ai_research"]={
            "status":"HISTORICAL_OR_STUB_RUN_NO_PAID_FRESH_RESEARCH",
            "ai_completed_review_only":0,"outreach_authorized":False}

    expansion = None
    if not skip_collection and runner is None:
        try:
            from gta_ontario_expansion_daily import run as run_ontario_expansion
            expansion = run_ontario_expansion(results, ws, not_before=run_threshold)
            report["ontario_expansion"] = {k: expansion[k] for k in (
                "status", "configured_total", "configured_new", "new_live_verified",
                "authorized_snapshot_rows", "live_review_rows", "verified_first_publications", "verified_buyers")}
            report["ontario_expansion"]["access_requests"] = expansion.get("access_requests",{})
            enrichment = expansion.get("document_enrichment",{})
            report["ontario_expansion"]["document_enrichment"] = {
                "status": enrichment.get("status","NOT_RUN"),
                "review_documents": len(enrichment.get("rows",[])),
                "ocr_attempted": enrichment.get("ocr_attempted",0),
                "captured_pdf_rows_added": enrichment.get("captured_pdf_rows_added",0),
                "captured_pdf_permission_held": enrichment.get("captured_pdf_permission_held",0),
                "publication": False,
            }
            media = expansion.get("meeting_media",{})
            report["ontario_expansion"]["meeting_media"] = {"status":media.get("status","NOT_RUN"),"review_documents":len(media.get("rows",[])),"publication":False}
        except Exception as exc:
            report["ontario_expansion"] = {"status": "EXPANSION_FAILED",
                                           "error": str(exc)[:200]}
    else:
        report["ontario_expansion"] = {"status": "NOT_RUN_HISTORICAL_OR_TEST_MODE"}

    # Include lifecycle evidence in the daily archive. Paid lifecycle refreshes are manual.
    if not skip_collection and runner is None:
        try:
            from gta_project_lifecycle_50 import run as run_lifecycle
            lifecycle = run_lifecycle(results, collected_since=run_threshold
                                      if report["fresh_collection_verified"] or report["partial_collection_usable"] or (expansion and (expansion.get("document_enrichment",{}).get("rows") or expansion.get("meeting_media",{}).get("rows"))) else None)
            report["project_lifecycle_50"] = lifecycle
            print(f"PROJECT LIFECYCLE: {lifecycle['watchlist_count']} tracked, "
                  f"{lifecycle['projects_compared_against_collected_sources']} compared with current collected evidence, "
                  f"{lifecycle['ai_reviewed_today']} paid reviews today.", flush=True)
        except (OSError, ValueError, TypeError, KeyError, ImportError, RuntimeError) as exc:
            report["project_lifecycle_50"] = {"status": "LIFECYCLE_TRACKER_FAILED",
                "error_type": type(exc).__name__, "outreach_authorized": False}
    else:
        report["project_lifecycle_50"] = {"status": "HISTORICAL_OR_STUB_RUN_NO_PAID_RESEARCH"}
    save()

    # Corporate review is opt-in and does not gate municipal collection or publish leads.
    if not skip_collection and runner is None:
        try:
            from gta_corporate_daily import run_daily as run_corporate_daily
            report["corporate_intelligence"] = run_corporate_daily(results)
        except (OSError, ValueError, TypeError, KeyError, ImportError, RuntimeError) as exc:
            report["corporate_intelligence"] = {
                "status": "CORPORATE_REVIEW_HELD", "error_type": type(exc).__name__,
                "publication": False, "outreach_authorized": False}
    else:
        report["corporate_intelligence"] = {
            "status": "NOT_RUN_HISTORICAL_OR_TEST_MODE", "publication": False}
    save()

    # Independent free-source review; never gates municipal collection.
    if not skip_collection and runner is None:
        try:
            from gta_free_source_daily import run_daily as run_free_sources
            report["free_corporate_sources"] = run_free_sources(results)
        except (OSError, ValueError, TypeError, KeyError, ImportError, RuntimeError) as exc:
            report["free_corporate_sources"] = {
                "status": "FREE_SOURCE_REVIEW_HELD", "error_type": type(exc).__name__,
                "publication": False}
    else:
        report["free_corporate_sources"] = {
            "status": "NOT_RUN_HISTORICAL_OR_TEST_MODE", "publication": False}
    save()

    # Consolidated evidence review uses only successful source lanes from this run.
    if not skip_collection and runner is None:
        try:
            from gta_cross_source_lifecycle_review import run as cross_source
            report["cross_source_lifecycle_review"] = cross_source(
                results, report["corporate_intelligence"], report["free_corporate_sources"])
        except (OSError, ValueError, TypeError, KeyError, ImportError, RuntimeError) as exc:
            report["cross_source_lifecycle_review"] = {
                "status": "CROSS_SOURCE_REVIEW_HELD", "error_type": type(exc).__name__,
                "publication": False}
    else:
        report["cross_source_lifecycle_review"] = {
            "status": "NOT_RUN_HISTORICAL_OR_TEST_MODE", "publication": False}
    save()

    # Read only the approved public release; identity candidates never become live leads.
    if not skip_collection and runner is None:
        try:
            from gta_lifecycle_public_review import run_daily as run_public_lifecycle_review
            report["public_lifecycle_review"] = run_public_lifecycle_review(results)
        except (OSError, ValueError, TypeError, KeyError, ImportError, RuntimeError) as exc:
            report["public_lifecycle_review"] = {
                "status": "REVIEW_QUEUE_HELD", "error_type": type(exc).__name__,
                "validation_code": (str(exc).split(":", 1)[0]
                    if isinstance(exc, ValueError) and
                    __import__("re").fullmatch(r"[A-Z0-9_]{3,100}", str(exc).split(":", 1)[0])
                    else "UNCLASSIFIED"),
                "publication": False, "outreach_authorized": False}
    else:
        report["public_lifecycle_review"] = {"status": "NOT_RUN_HISTORICAL_OR_TEST_MODE",
                                             "publication": False}
    save()

    if package_pilot:
        try:
            from gta_package_pilot import run as prepare_package_pilot
            report["package_pilot"] = prepare_package_pilot(
                results, collected=report["project_lifecycle_50"].get(
                    "collected_source_check_performed", False))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            report["package_pilot"] = {"status": "PACKAGE_PILOT_HELD",
                                       "error_type": type(exc).__name__}
        print("PACKAGE PILOT: " + report["package_pilot"]["status"], flush=True)
        save()

    if deferred_harness:
        row = run_stage(*deferred_harness)
        inspect_harness()
        save()
        print(row["name"] + ": " + row["status"] + " | " + row["log"], flush=True)

    # The legacy combined-universe Top 10 AI pass remains a separately
    # budget-governed research summary; five-day AI has priority above.
    # This is now the ONLY paid Top 10 model assessment on real full runs.
    # It begins after the combined 24-city input is built; legacy stage above
    # is intentionally deferred so the owner does not pay for two 24-project
    # reviews or receive a legacy-only DeepSeek ranking.
    if (not skip_collection and runner is None and
            report.get("combined_24_city_collection", {}).get("status") ==
                "COMBINED_16_PLUS_8_RESEARCH_ONLY_NOT_CUSTOMER_RELEASE"):
        try:
            from gta_ai_top10_reranker import run as review_deepseek_24
            use28=(report.get("combined_28_city_collection",{}).get("status")==
                   "COMBINED_28_CITY_RESEARCH_ONLY_LIVE_SOURCE_GATED")
            western=report.get("western_31_city_corridor",{})
            # The western collector does not authorize paid AI merely by
            # configuring 31 cities. Only independently admitted WEST_3
            # candidates can activate the 31-city selection path.
            qualified_western=int(western.get("candidate_rows_new_cities_promoted_to_ai") or 0)
            use31=(use28 and
                   western.get("status")=="COMBINED_31_CITY_SOURCE_RIGHTS_GATED_RESEARCH"
                   and qualified_western>0)
            combined_ai = review_deepseek_24(results, paid=allow_paid and report["fresh_collection_verified"],
                                combined_24=not use28,
                                combined_28=use28 and not use31,
                                combined_31=use31)
            report["ai_top10_preselection"] = {
                "status": combined_ai["status"],
                "selection_scope": ("COMBINED_31" if use31 else "COMBINED_28" if use28 else "COMBINED_16_PLUS_8"),
                "candidate_count": combined_ai["candidate_count"],
                "candidate_cities": combined_ai.get("candidate_cities", []),
                "candidate_cohorts": combined_ai.get("candidate_cohorts", {}),
                "reviewed_count": combined_ai["reviewed_count"],
                "paid_model_calls": combined_ai["paid_model_calls"],
                "live_sources_retrieved": combined_ai.get("live_sources_retrieved", 0),
                "applies_to_top10": combined_ai.get("combined_model_applied", False),
                "final_top10_csv": combined_ai.get("combined_final_top10", ""),
                "verified_buyers": 0, "verified_supplier_contracts": 0,
                "outreach_authorized": False,
            }
            report["combined_24_city_collection"]["ai_model_scope"] = \
                "COMBINED_16_PLUS_8"
            report["combined_24_city_collection"]["model_decisions_applied"] = \
                bool(combined_ai.get("combined_model_applied"))
            report["combined_24_city_collection"]["upstream_deepseek_did_not_review_expansion_cities"] = \
                not bool(combined_ai.get("combined_model_applied"))
            report["combined_24_city_collection"]["final_top10"] = \
                combined_ai.get("combined_final_top10", "")
            print(("31" if use31 else "28" if use28 else "24")+"-CITY DEEPSEEK REVIEW: "
                  + combined_ai["status"]
                  + " | reviewed " + str(combined_ai["reviewed_count"])
                  + "/" + str(combined_ai["candidate_count"])
                  + " | model calls: " + str(combined_ai["paid_model_calls"])
                  + " | AI applied: " + str(bool(combined_ai.get("combined_model_applied"))),
                  flush=True)
        except (OSError, ValueError, TypeError, RuntimeError, ImportError,
                KeyError, AttributeError) as exc:
            # Materialize a *clearly deterministic* final combined Top 10 in
            # case paid review was missing/invalid, rather than resurfacing a
            # stale previous AI-approved file.
            try:
                from gta_24_city_ai_selection import finalize
                fallback = finalize(results)
                fallback_status = fallback["status"]
            except (OSError, ValueError, TypeError, KeyError, ImportError):
                fallback_status = "FINAL_FALLBACK_NOT_WRITTEN"
            report["ai_top10_preselection"] = {
                "status": "COMBINED_24_AI_REVIEW_HELD",
                "error_type": type(exc).__name__,
                "selection_scope": "COMBINED_16_PLUS_8",
                "final_fallback": fallback_status,
                "applies_to_top10": False,
                "verified_buyers": 0,
            }
            report["combined_24_city_collection"]["model_decisions_applied"] = False
    else:
        if not skip_collection and runner is None:
            report["ai_top10_preselection"] = {
                "status": "COMBINED_24_INPUT_INCOMPLETE_PAID_AI_NOT_STARTED",
                "applies_to_top10": False,
                "verified_buyers": 0,
            }


    # Provide an independent, read-only breakdown of the *local software*
    # guard. Reservations and estimates are NOT DeepSeek provider invoices.
    # The SQLite files are opened read-only and remain unchanged.
    if not skip_collection:
        try:
            from gta_ai_budget_guard_diagnostic import run as run_ai_guard_diagnostic
            audit = run_ai_guard_diagnostic(results)
            report["deepseek_guard_diagnostic"] = {
                "status": audit["status"],
                "provider_billing_verified": False,
                "provider_actual_billed_usd": None,
                "shared_completed_estimate_usd": audit["shared_ledger"].get(
                    "completed_estimate_usd"),
                "shared_unresolved_reserved_usd": audit["shared_ledger"].get(
                    "unresolved_reserved_usd"),
                "local_guard_usage_usd_not_provider_billing": audit[
                    "shared_ledger"].get("local_guard_usage_usd"),
            }
        except (OSError, ValueError, TypeError, ImportError) as exc:
            report["deepseek_guard_diagnostic"] = {
                "status": "BUDGET_GUARD_AUDIT_HELD",
                "error_type": type(exc).__name__,
                "provider_billing_verified": False,
            }

    # Read-only quality report is part of post-run evidence accounting, not a
    # new collector/stage. Preserve the established seven-stage contract.
    if not skip_collection:
        try:
            from gta_source_quality_v1 import run as run_source_quality
            quality = run_source_quality(results)
            report["source_quality"] = {
                "status": quality["status"],
                "municipalities_with_records": quality.get("municipalities_with_records", 0),
                "citywide_verified": 0,
                "buyer_leads_verified": 0,
                "report": str(results / "GTA_RADAR_SOURCE_QUALITY_V1.json"),
            }
        except (OSError, ValueError, ImportError) as exc:
            report["source_quality"] = {
                "status": "SOURCE_QUALITY_REPORT_FAILED",
                "error_type": type(exc).__name__,
            }
    else:
        report["source_quality"] = {"status": "NOT_RUN_HISTORICAL_MODE"}

    # The existing daily collector already captures vetted official PDF
    # files, but the council agenda parser only consumed an owner-created
    # input manifest. Preserve that strict parser AND bridge its existing
    # SHA-checked capture audits into a separate page-cited evidence queue.
    # No new downloads, no guessed publication dates or project joins.
    if not skip_collection:
        try:
            from gta_council_captured_pdf_bridge import review as review_captured_pdf
            cpdf = review_captured_pdf(results)
            report["council_captured_pdf_evidence"] = {
                "status": "CAPTURED_SOURCE_EVIDENCE_REVIEW_ONLY",
                "captured_official_pdfs_inspected":
                    cpdf["captured_official_pdfs_inspected"],
                "pdfs_with_keyword_evidence":
                    cpdf["pdfs_with_keyword_evidence"],
                "page_cited_segments": cpdf["page_cited_segments"],
                "exact_application_id_text_mentions_for_review":
                    cpdf["exact_application_id_text_mentions_for_review"],
                "verified_project_links": 0,
                "new_paid_calls": 0,
            }
        except (OSError, ValueError, TypeError, ImportError) as exc:
            report["council_captured_pdf_evidence"] = {
                "status": "CAPTURED_PDF_BRIDGE_HELD",
                "error_type": type(exc).__name__}
    else:
        report["council_captured_pdf_evidence"] = {
            "status": "NOT_RUN_HISTORICAL_MODE"}

    # Reconcile saved official planning IDs with city-scoped private projects.
    # Review-only, no new downloads or buyer/open-contract assertions.
    if not skip_collection:
        try:
            from gta_project_document_reconciliation import review as reconcile_documents
            joins = reconcile_documents(results)
            report["project_document_reconciliation"] = joins
        except (OSError, ValueError, TypeError, ImportError) as exc:
            report["project_document_reconciliation"] = {
                "status": "PROJECT_DOCUMENT_RECONCILIATION_HELD",
                "error_type": type(exc).__name__}
    else:
        report["project_document_reconciliation"] = {
            "status": "NOT_RUN_HISTORICAL_MODE"}

    # Read-only registry and explicitly registered PDF evidence review.
    # No new source fetch, extra stage, AI spend, or outreach.
    try:
        from gta_municipal_platform_registry import run as run_platform_registry
        platforms = run_platform_registry(results)
        report["platform_registry"] = {
            "status": platforms["status"],
            "source_count": platforms["source_count"],
            "known_platform_sources": platforms["known_platform_sources"],
        }
    except (OSError, ValueError, ImportError) as exc:
        report["platform_registry"] = {
            "status": "PLATFORM_REGISTRY_HELD",
            "error_type": type(exc).__name__,
        }
    if not skip_collection:
        try:
            from gta_registered_document_evidence import run as run_document_evidence
            review = run_document_evidence(ws, results)
            report["registered_document_evidence"] = {
                "status": review["status"],
                "documents_registered": review.get("documents_registered", 0),
                "segments_for_manual_review": review.get("segments_for_manual_review", 0),
                "project_leads_verified": 0,
            }
        except (OSError, ValueError, ImportError) as exc:
            report["registered_document_evidence"] = {
                "status": "REGISTERED_DOCUMENT_EVIDENCE_HELD",
                "error_type": type(exc).__name__,
            }
    else:
        report["registered_document_evidence"] = {
            "status": "NOT_RUN_HISTORICAL_MODE",
        }

    # Saved captions can be reviewed without fetching or transcribing media.
    # Missing explicit manifest means no caption evidence; historical-only runs
    # do not reinterpret saved material as today's newly collected source.
    if not skip_collection:
        try:
            from gta_local_caption_evidence import run as run_caption_evidence
            captions = run_caption_evidence(ws, results)
            report["local_caption_evidence"] = {
                "status": captions["status"],
                "caption_files": captions.get("caption_files", 0),
                "mentions_for_review": captions.get("mentions_for_review", 0),
                "verified_projects": 0,
            }
        except (OSError, ValueError, ImportError) as exc:
            report["local_caption_evidence"] = {
                "status": "CAPTION_REVIEW_HELD",
                "error_type": type(exc).__name__,
            }
    else:
        report["local_caption_evidence"] = {
            "status": "NOT_RUN_HISTORICAL_MODE",
        }

    # Correlate existing application IDs with saved council excerpts, never
    # promote text mentions to verified projects, applicants or purchasing leads.
    if not skip_collection:
        try:
            from gta_cross_source_evidence_reconciliation import run as run_reconciliation
            recon = run_reconciliation(results)
            report["cross_source_reconciliation"] = {
                "status": recon["status"],
                "mentions_considered": recon["mentions_considered"],
                "exact_id_review_candidates": recon["exact_id_review_candidates"],
                "unmatched_or_ambiguous_mentions": recon["unmatched_or_ambiguous_mentions"],
                "independently_verified_project_links": 0,
            }
        except (OSError, ValueError, ImportError) as exc:
            report["cross_source_reconciliation"] = {
                "status": "RECONCILIATION_HELD",
                "error_type": type(exc).__name__,
            }
    else:
        report["cross_source_reconciliation"] = {
            "status": "NOT_RUN_HISTORICAL_MODE",
        }

    # Reconcile exact-ID source-backed AI research from the preceding harness
    # into review-only project roles, status conflicts and supplier priority.
    # No API call, company entity verification or changed collector DB.
    try:
        from gta_ai_project_evidence_bridge import run as run_ai_bridge
        ai_bridge = run_ai_bridge(results)
        report["ai_project_evidence_bridge"] = {
            "status": ai_bridge["status"],
            "project_candidates": ai_bridge.get("project_candidates", 0),
            "source_supported_role_claims": ai_bridge.get(
                "source_supported_role_claims_not_legal_verification", 0),
            "address_or_lifecycle_conflict_candidates": ai_bridge.get(
                "projects_with_address_or_lifecycle_conflicts", 0),
            "verified_buyers": 0, "verified_open_supplier_packages": 0,
            "paid_ai_usd": 0,
        }
    except (OSError, ValueError, TypeError, ImportError) as exc:
        report["ai_project_evidence_bridge"] = {
            "status": "AI_SOURCE_EVIDENCE_BRIDGE_HELD",
            "error_type": type(exc).__name__,
        }

    # Build an evidence graph from existing facility/research and council
    # review files. Company names remain unverified, project-scoped mentions;
    # no contacts, buyer assertions, source fetches or paid AI.
    if not skip_collection:
        try:
            from gta_project_company_evidence_graph import run as run_role_graph
            role_graph = run_role_graph(results)
            report["project_company_evidence_graph"] = {
                "status": role_graph["status"],
                "project_candidates": role_graph["project_candidates"],
                "organization_mentions": role_graph["organization_mentions"],
                "claimed_relationships": role_graph["claimed_relationships"],
                "role_conflicts": role_graph["role_conflicts"],
                "council_id_context_links": role_graph["council_id_context_links"],
                "ai_source_supported_role_claims": role_graph.get(
                    "ai_source_supported_role_claims", 0),
                "ai_review_conflict_candidates": role_graph.get(
                    "ai_review_conflict_candidates", 0),
                "verified_project_company_roles": 0,
                "verified_buyers": 0,
            }
        except (OSError, ValueError, ImportError) as exc:
            report["project_company_evidence_graph"] = {
                "status": "PROJECT_COMPANY_GRAPH_HELD",
                "error_type": type(exc).__name__,
            }
    else:
        report["project_company_evidence_graph"] = {
            "status": "NOT_RUN_HISTORICAL_MODE",
        }

    # Source-backed buyer/supplier research queue. Operator attestations live
    # outside exported run results and never authorize outreach or live claims.
    if not skip_collection:
        try:
            from gta_supplier_verification_gate import run as run_supplier_gate
            verification = run_supplier_gate(results, ws)
            report["company_procurement_review"] = {
                "status": verification["status"],
                "source_graph_role_claims": verification.get("source_graph_role_claims", 0),
                "reviewer_attested_role_claims": verification.get("reviewer_attested_role_claims", 0),
                "reviewer_attested_open_tender_needing_live_recheck":
                    verification.get("reviewer_attested_open_tender_needing_live_recheck", 0),
                "held_or_conflicting_decisions":
                    verification.get("held_or_conflicting_decisions", 0),
                "verified_buyers": 0,
                "verified_open_supplier_contracts": 0,
                "outreach_authorized": False,
            }
        except (OSError, ValueError, TypeError, ImportError) as exc:
            report["company_procurement_review"] = {
                "status": "COMPANY_PROCUREMENT_GATE_HELD",
                "error_type": type(exc).__name__,
            }
    else:
        report["company_procurement_review"] = {
            "status": "NOT_RUN_HISTORICAL_MODE",
        }

    # Zero-cost cross-source internal analyst shortlist. This is a research
    # priority list, NOT a customer lead file or a verified buyer/contact list.
    # It is generated after the AI bridge and supplier review, using current
    # source-event dates and explicit unknown procurement status.
    try:
        from gta_commercial_qualification_review import run as qualify_review
        q = qualify_review(results)
        report["commercial_qualification_worklist"] = {
            "status": q["status"],
            "source_rows": q["source_rows"],
            "internal_top_10_count": q["internal_top_10_count"],
            "verified_buyers": 0,
            "verified_open_supplier_contracts": 0,
            "paid_ai_calls": 0,
            "outreach_authorized": False,
        }
    except (OSError, ValueError, TypeError, ImportError) as exc:
        report["commercial_qualification_worklist"] = {
            "status": "INTERNAL_COMMERCIAL_WORKLIST_HELD",
            "error_type": type(exc).__name__,
        }

    # Connect the saved federal machinery research to existing company and
    # municipal identities AFTER the combined master has been built. No paid
    # research is automatically initiated from grant keyword matches.
    try:
        from gta_industrial_buyer_investigation_queue import run as industrial_handoff
        report["industrial_buyer_investigation_handoff"] = industrial_handoff(results)
    except (OSError,ValueError,TypeError,ImportError) as exc:
        report["industrial_buyer_investigation_handoff"] = {
            "status":"INDUSTRIAL_RESEARCH_HANDOFF_HELD",
            "error_type":type(exc).__name__,
            "verified_project_buyers":0,
            "verified_open_equipment_orders":0,
        }

    # Reconcile V6 permit changes with independent municipal application
    # collector change feeds. Preserve source-specific change dates and city
    # collection diagnostics; never relabel historical baselines as new.
    try:
        from gta_unified_municipal_daily import run as unified_changes
        report["unified_municipal_daily_changes"] = unified_changes(
            results, not_before=run_threshold if not skip_collection and runner is None else None)
    except (OSError, ValueError, TypeError, ImportError) as exc:
        report["unified_municipal_daily_changes"] = {
            "status":"UNIFIED_MUNICIPAL_CHANGE_RECONCILIATION_HELD",
            "error_type":type(exc).__name__,
            "verified_first_publications":0,"verified_buyers":0,
        }

    # Freshness-first output is separate from the historical combined AI
    # Top 10. Pull the current daily new/changed feed into both commercial
    # research lanes, while retaining older prospects in a watchlist.
    try:
        from gta_freshness_first_daily_selection import run as fresh_select
        report["freshness_first_daily_selection"] = fresh_select(results)
    except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
        report["freshness_first_daily_selection"] = {
            "status": "FRESH_DAILY_SELECTION_HELD",
            "error_type": type(exc).__name__,
            "verified_first_publications": 0,
            "verified_buyers": 0,
            "verified_open_supplier_contracts": 0,
        }

    # Customer evidence release is SEPARATE from freshness-ranked internal
    # research. No buyer or live open tender may be certified by source dates,
    # model text, corporate contact pages or same-address records alone.
    if not skip_collection:
        try:
            from gta_fresh_customer_release_gate import run as release_fresh
            customer_release = release_fresh(results, workspace=ws, five_day=True,
                include_procurement="sources" in report.get("public_procurement", {}),
                include_shortlist=report["fresh_collection_verified"] and
                report["freshness_first_daily_selection"]["status"] ==
                "FRESHNESS_FIRST_DAILY_RESEARCH_ONLY")
            report["fresh_customer_release_gate"] = {
                "status": customer_release["status"],
                "selection_window_days_inclusive": customer_release["selection_window_days_inclusive"],
                "evidence_worklist": str(results / "GTA_RADAR_FRESH_EVIDENCE_WORKLIST.csv"),
                "candidates_considered": customer_release["candidates_considered"],
                "reviewed_source_matched_early_warnings": customer_release[
                    "reviewed_source_matched_early_warnings"],
                "held_research_candidates": customer_release["held_research_candidates"],
                "reviewed_open_listings_pending_live_recheck": customer_release[
                    "reviewed_open_listings_pending_live_recheck"],
                "independently_live_verified_open_supplier_contracts": 0,
                "outreach_authorized": False, "paid_calls": 0,
            }
        except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
            # If a review manifest is corrupt, never leave a stale READY CSV
            # from a previous run in the current export directory.
            from gta_fresh_customer_release_gate import EARLY, OPEN
            for name in (EARLY, OPEN):
                (results / name).write_text("", encoding="utf-8")
            report["fresh_customer_release_gate"] = {
                "status": "EVIDENCE_GATE_FAILURE_CUSTOMER_RELEASE_BLOCKED",
                "error_type": type(exc).__name__,
                "independently_live_verified_open_supplier_contracts": 0,
                "outreach_authorized": False,
            }
    else:
        report["fresh_customer_release_gate"] = {
            "status": "HISTORICAL_MODE_NO_CURRENT_CUSTOMER_RELEASE",
            "outreach_authorized": False,
        }

    # Local research is optional evidence, never a publication or collection gate.
    report["local_qwen"] = {"status": "NOT_RUN_HISTORICAL_OR_TEST_MODE"}
    fresh_selection=report.get("freshness_first_daily_selection",{})
    fresh_research=bool(fresh_selection.get("equipment_all_research_count") or fresh_selection.get("general_all_research_count"))
    if not skip_collection and runner is None and (fresh_research or (expansion and (expansion.get("new_live_verified") or expansion.get("document_enrichment",{}).get("rows") or expansion.get("meeting_media",{}).get("rows")))):
        try:
            import os
            from gta_comintel_local_ai import run as local_research
            local_out = results / "LOCAL_QWEN_REVIEW" / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            publisher_file = ws / "ONTARIO_AUTHORIZED_INPUTS" / "qwen_publisher_permissions.json"
            publisher_approvals = json.loads(publisher_file.read_text(encoding="utf-8")) if publisher_file.is_file() else {}
            local_research(results, local_out, key=os.environ.get("TAVILY_API_KEY") if tavily_enabled else None,
                           not_before=dt.datetime.fromisoformat(started)-dt.timedelta(seconds=3),
                           expansion_report=expansion,radar_enabled=fresh_research,
                           free_discovery=True,publisher_approvals=publisher_approvals)
            report["local_qwen"] = json.loads((local_out / "status.json").read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError, ImportError) as exc:
            report["local_qwen"] = {"status": "LOCAL_RESEARCH_HELD", "error_type": type(exc).__name__}
        print("LOCAL QWEN: " + report["local_qwen"]["status"], flush=True)

    passed = sum(x["status"] == "PASSED" for x in report["stages"])
    failed = [x["name"] for x in report["stages"]
              if x["status"] == "FAILED"]
    report["stage_successes"] = passed
    report["failed_stages"] = failed
    integrated_diag=report.get("daily_radar_diagnostics",{}).get("integrated",{})
    industrial_warnings = []
    source_reports = {
        "ero": (results / "INDUSTRIAL_PILOT" / "GTA_RADAR_INDUSTRIAL_EQUIPMENT_STATUS.json",
                "collection_health", {"PARTIAL_OFFICIAL_NOTICE_COLLECTION"}),
        "announcements": (results / "GTA_RADAR_INDUSTRIAL_ANNOUNCEMENT_STATUS.json",
                          "status", {"PARTIAL_OFFICIAL_FEED_COLLECTION", "NO_OFFICIAL_FEEDS_WITH_ITEMS"}),
        "fulltext": (results / "GTA_RADAR_FULLTEXT_INDUSTRIAL_STATUS.json",
                     "status", {"FULLTEXT_SOURCE_RESEARCH_WITH_GAPS"}),
    }
    if not skip_collection:
        for name, (path, field, partial) in source_reports.items():
            try:
                if path.stat().st_mtime < run_threshold:
                    continue
                source_status = json.loads(path.read_text(encoding="utf-8-sig"))
                if source_status.get(field) in partial:
                    industrial_warnings.append({
                        "source": name, "status": source_status[field],
                        "report_file": str(path),
                    })
            except (OSError, ValueError, TypeError) as exc:
                report["industrial_source_health_" + name] = {
                    "status": "SOURCE_HEALTH_REPORT_UNAVAILABLE",
                    "error_type": type(exc).__name__,
                }
    report["optional_source_warnings"]={
        "optional_failed_stages":integrated_diag.get("optional_failed_stages") or [],
        "blocked_sources":integrated_diag.get("blocked_sources") or [],
        "details":integrated_diag.get("stage_errors") or [],
        "industrial_source_warnings": industrial_warnings}
    has_warnings=bool(report["optional_source_warnings"]["optional_failed_stages"]
                      or report["optional_source_warnings"]["blocked_sources"]
                      or industrial_warnings
                      or report.get("company_change_diagnostics", {}).get("status") not in (None, "REVIEW_ONLY")
                      or report.get("ontario_expansion", {}).get("status") == "PARTIAL_EXPANSION_RESEARCH_ONLY"
                      or report.get("combined_24_city_source_readiness", {}).get("blocked_city_names")
                      or any(report.get(key, {}).get("status") not in (None, "COLLECTED")
                             for key in ("public_procurement", "utility_milestones")))
    report["status"] = (
        "ALL_STAGES_RAN_WITH_SOURCE_WARNINGS_REVIEW_ONLY"
        if not failed and not skip_collection and has_warnings
        else "ALL_STAGES_RAN_REVIEW_ONLY" if not failed and not skip_collection
        else "REVIEW_COMPLETED_WITH_FAILURES" if failed
        else "SAVED_DATA_REVIEW_ONLY_NO_NEW_COLLECTION"
    )
    if (not skip_collection and runner is None and
            report.get("combined_24_city_collection", {}).get("status") !=
            "COMBINED_16_PLUS_8_RESEARCH_ONLY_NOT_CUSTOMER_RELEASE"):
        report["status"] = "COMBINED_24_CITY_INTEGRATION_FAILED"
    if (not skip_collection and runner is None and
            report.get("combined_24_city_source_readiness", {}).get("status") !=
            "24_CITY_SOURCE_READINESS_AUDITED_PARTIAL_UNLESS_PROVEN"):
        report["status"] = "COMBINED_24_CITY_SOURCE_READINESS_AUDIT_FAILED"
    report["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    report["report_html"] = str(index)
    save()
    render()
    # Create one dated, bounded export *after* the final integration manifest
    # is written. Never include SQLite, API keys or live collector credentials.
    # Failure to package is reported, not disguised as a complete run.
    try:
        from gta_daily_result_archive import create as create_archive
        package = create_archive(results)
        report["archive_status"] = "CREATED_REVIEW_ONLY"
        report["run_archive"] = package["archive"]
        report["run_archive_freshness_gate"] = package["freshness_gate"]
        print("DATED REVIEW ZIP: " + package["archive"], flush=True)
    except (OSError, ValueError, RuntimeError, ImportError) as exc:
        report["archive_status"] = "FAILED_NOT_PACKAGED"
        report["archive_error"] = type(exc).__name__ + ": " + str(exc)[:250]
        print("ARCHIVE FAILED: " + report["archive_error"], flush=True)
    save()
    render()
    print("FULL RUN REPORT: " + str(index), flush=True)
    print("FULL RUN MANIFEST: " + str(manifest), flush=True)
    combined_success = (skip_collection or runner is not None or
        report.get("combined_24_city_collection", {}).get("status") ==
            "COMBINED_16_PLUS_8_RESEARCH_ONLY_NOT_CUSTOMER_RELEASE")
    source_audit_success = (skip_collection or runner is not None or
        report.get("combined_24_city_source_readiness", {}).get("status") ==
            "24_CITY_SOURCE_READINESS_AUDITED_PARTIAL_UNLESS_PROVEN")
    if not combined_success:
        print("RUN NOT COMPLETE: 24-city integration failed. See manifest.", flush=True)
    return 0 if not failed and combined_success and source_audit_success and report["archive_status"] == "CREATED_REVIEW_ONLY" and report["ontario_expansion"]["status"] != "EXPANSION_FAILED" else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", help="Existing Desktop/new data workspace")
    parser.add_argument("--industrial-limit", type=int, default=10)
    parser.add_argument("--skip-collection", action="store_true",
                        help="Explicit historical-only review; cannot claim fresh run")
    parser.add_argument("--unattended", action="store_true",
                        help="Accepted for the batch shortcut; controls console pause only")
    paid = parser.add_mutually_exclusive_group()
    paid.add_argument("--no-paid-ai", action="store_true",
                      help="Disable paid model calls and Tavily; local Qwen still runs")
    paid.add_argument("--paid-ai", action="store_true",
                      help="Explicitly enable legacy paid DeepSeek research")
    parser.add_argument("--no-tavily", action="store_true", help="Disable optional Tavily search")
    parser.add_argument("--package-pilot", action="store_true",
                        help="Build the private ten-project equipment and HVAC worklist")
    args = parser.parse_args()
    try:
        return execute(args.workspace, industrial_limit=args.industrial_limit,
                       skip_collection=args.skip_collection, allow_paid=args.paid_ai,
                       package_pilot=args.package_pilot,
                       tavily_enabled=not (args.no_paid_ai or args.no_tavily))
    except (OSError, ValueError, FileNotFoundError) as exc:
        print("Cannot start Radar: " + type(exc).__name__ + ": " + str(exc))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
