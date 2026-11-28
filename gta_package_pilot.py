"""Prepare the private equipment and HVAC pilot from the imported Radar baseline."""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from zipfile import ZipFile

from gta_lifecycle_baseline import BASELINE_FILE, read_baseline
from gta_project_lifecycle_50 import FOLDER
from gta_public_procurement import _write_csv, _write_json

# Fixed cohort for comparison over successive runs. Include funding, construction
# and operating examples. HVAC equipment manufacturing is a product, not a
# claim that the factory itself is buying HVAC.
COHORT = ("LC-004", "LC-009", "LC-012", "LC-018", "LC-021", "LC-022",
          "LC-033", "LC-055", "LC-065", "LC-098")
TRACKER = "GTA_RADAR_PACKAGE_PILOT.csv"
CHANGES = "GTA_RADAR_PACKAGE_PILOT_CHANGES.csv"
STATUS = "GTA_RADAR_PACKAGE_PILOT_STATUS.json"
COLUMNS = ("project_id", "company", "location", "baseline_project_stage",
           "baseline_date", "trade", "package_status", "scope_note", "verified_deadline", "verified_supplier_route",
           "baseline_timing_note", "baseline_source_links", "candidate_source_links",
           "collector_comparison_date", "evidence_status", "supplier_next_action")


def _source_links(project_id, scope, sources):
    references = re.findall(r"\[(" + re.escape(project_id) + r"/[^\]]+)\]", scope)
    urls = [sources[ref] for ref in references if ref in sources]
    return " | ".join(dict.fromkeys(urls))


def run(results, *, baseline_path=BASELINE_FILE, today=None, collected=None):
    root = Path(results)
    day = (today or dt.date.today()).isoformat()
    tracker, changes = [], []
    history = root / FOLDER / "package-pilot"
    state = history / (day + ".json")
    baseline_date = ""
    if Path(baseline_path).is_file():
        manifest, projects = read_baseline(baseline_path)
        baseline_date = manifest["reviewed_on"]
        with ZipFile(baseline_path) as archive:
            source_rows = json.loads(archive.read("investigation_tables.json"))["Sources"]["cells"][1:]
        urls = {row[0]: row[6] for row in source_rows
                if len(row) >= 7 and isinstance(row[6], str) and row[6].startswith("https://")}
        evidence_path = root / FOLDER / ("collected-sources-" + day + ".json")
        mentions = (json.loads(evidence_path.read_text(encoding="utf-8")).get(
            "project_name_mentions_for_review", {}) if collected and evidence_path.is_file()
            else {})
        for pid in COHORT:
            item = projects[pid]
            candidate_links = " | ".join(dict.fromkeys(
                row["source_url"] for row in mentions.get(pid, [])))
            stage = dict(project_id=pid, company=item["name"], location=item["location"],
                         baseline_project_stage=item["lifecycle"], baseline_date=baseline_date,
                         package_status="UNKNOWN", verified_deadline="", verified_supplier_route="",
                         baseline_timing_note=item["timing"],
                         candidate_source_links=candidate_links,
                         collector_comparison_date=day if collected else "",
                         evidence_status=("POSSIBLE_COMPANY_MATCH_REVIEW_REQUIRED" if candidate_links
                                          else "NO_MATCH_IN_COLLECTED_FEEDS" if collected
                                          else "NO_CURRENT_COLLECTED_EVIDENCE"))
            tracker.append(dict(stage, trade="Equipment", scope_note=item["equipment"],
                                baseline_source_links=_source_links(pid, item["equipment"], urls),
                                supplier_next_action="Confirm exact machinery package, buying entity, awards and vendor response route."))
            tracker.append(dict(stage, trade="HVAC", scope_note="Facility HVAC package scope unconfirmed.",
                                baseline_source_links="",
                                supplier_next_action="Check plans and approvals for facility HVAC scope, contractor, package status and bid route."))
        history.mkdir(parents=True, exist_ok=True)
        earlier = sorted(p for p in history.glob("????-??-??.json") if p.stem < day)
        previous = json.loads(earlier[-1].read_text(encoding="utf-8")) if earlier else {}
        previous_rows = {(r["project_id"], r["trade"]): r for r in previous.get("rows", [])}
        for row in tracker:
            old = previous_rows.get((row["project_id"], row["trade"]))
            if old is None:
                continue
            for field in ("baseline_project_stage", "package_status", "candidate_source_links", "evidence_status"):
                if old[field] != row[field]:
                    changes.append({"project_id": row["project_id"], "trade": row["trade"],
                                    "field": field, "previous": old[field], "current": row[field],
                                    "previous_check": previous["as_of"], "check": day,
                                    "source_links": row["candidate_source_links"] or row["baseline_source_links"]})
        _write_json(state, {"as_of": day, "rows": tracker})
    _write_csv(root / TRACKER, tracker, COLUMNS)
    _write_csv(root / CHANGES, changes, ("project_id", "trade", "field", "previous",
                                         "current", "previous_check", "check", "source_links"))
    report = {"status": "INTERNAL_PACKAGE_WORKLIST" if tracker else "IMPORTED_BASELINE_MISSING",
              "as_of": day, "baseline_date": baseline_date, "projects": len(tracker) // 2,
              "worklist_rows": len(tracker), "verified_open_packages": 0,
              "unknown_package_rows": len(tracker), "comparison_changes": len(changes),
              "collected_source_comparison_available": bool(collected),
              "tracker": TRACKER, "changes": CHANGES, "paid_calls": 0,
              "publication_approved": False}
    _write_json(root / STATUS, report)
    return report
