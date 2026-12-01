"""Internal Alberta research priority queue; no buyer or publication claims."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path
from collections import Counter

from gta_alberta_municipal_pilot import clean, save_json

INDUSTRIAL_SECTORS = {"oil sands", "pipelines", "power", "oil and gas", "agriculture / forestry and related"}
FACILITY_SECTORS = {"institutional", "commercial / retail", "infrastructure", "commercial / retail and residential"}
MECHANICAL = re.compile(r"\b(?:hvac|chillers?|boilers?|refrigeration|ventilation|pumps?|compressors?|"
                        r"mechanical|water treatment|wastewater|processing|industrial|manufactur\w*|"
                        r"factory|warehouse|data cent(?:re|er)|cold storage|plant|generators?)\b", re.I)
FIELDS = ("queue", "priority", "score", "source", "record_id", "project_name_or_classification",
          "municipality", "address_or_location", "stage", "sector", "source_event_date", "date_basis",
          "value_raw", "value_basis", "developer_hint", "contractor_hint", "source_url", "licence_url",
          "attribution", "reason", "verification_required", "procurement_state")
TASK = ("Verify original dated evidence, exact site and scope, buyer/owner/operator role, public business "
        "contact route, contractor appointment and outstanding work packages; no inferred open procurement.")


def major_queue(rows):
    result = []
    for row in rows:
        if not row.get("review_candidate"):
            continue
        stage = clean(row.get("stage")).casefold()
        sector = clean(row.get("sector")).casefold()
        title = clean(row.get("project_name"))
        score = (4 if stage in ("announced", "proposed") else 1)
        reasons = ["Publisher stage: " + clean(row.get("stage"))]
        if sector in INDUSTRIAL_SECTORS:
            score += 4
            reasons.append("Industrial/energy sector")
        elif sector in FACILITY_SECTORS:
            score += 2
            reasons.append("Facility or infrastructure sector")
        if MECHANICAL.search(title):
            score += 3
            reasons.append("Relevant title keyword; scope unverified")
        result.append(dict(queue="MAJOR_LIFECYCLE_UNDATED", score=score,
                           source="alberta_major_projects", record_id=row["project_id"],
                           project_name_or_classification=title, municipality=row.get("municipality", ""),
                           address_or_location=row.get("location_raw", ""), stage=row.get("stage", ""),
                           sector=row.get("sector", ""), source_event_date="", date_basis="UNDATED_INVENTORY",
                           value_raw=row.get("estimated_cost_raw", ""), value_basis=row.get("cost_basis", ""),
                           developer_hint=row.get("developer_hint", ""), contractor_hint=row.get("contractor_hint", ""),
                           source_url=row["source_url"], licence_url=row.get("licence_url", ""),
                           attribution=row.get("attribution", ""), reason="; ".join(reasons),
                           verification_required=TASK, procurement_state="UNVERIFIED"))
    return sorted(result, key=lambda r: (-r["score"], r["record_id"]))


def municipal_queue(rows, allowed, today):
    result = []
    for row in rows:
        if row.get("source") not in allowed or row.get("review_state") != "MANUAL_REVIEW_NOT_BUYER_READY":
            continue
        try:
            day = dt.date.fromisoformat(row["source_date"])
        except (ValueError, KeyError):
            continue
        if not 0 <= (today-day).days <= 4:
            continue
        description = clean(row.get("description"))
        category = clean(row.get("category"))
        early = row.get("source") == "calgary_land_use" or "development" in row.get("source", "")
        relevant = bool(MECHANICAL.search(description + " " + category))
        score = (4 if early else 1) + (3 if relevant else 0)
        result.append(dict(queue="MUNICIPAL_RECENT_SOURCE_EVENT", score=score, source=row["source"],
                           record_id=row["record_id"], project_name_or_classification=description,
                           municipality=row.get("city", ""), address_or_location=row.get("address", ""),
                           stage=row.get("source_status", ""), sector=category,
                           source_event_date=day.isoformat(), date_basis=row.get("date_basis", ""),
                           value_raw=row.get("estimated_value_cad", ""), value_basis="Municipal estimate, CAD; not contract value",
                           developer_hint="", contractor_hint="", source_url=row["source_url"],
                           licence_url=row.get("licence_url", ""), attribution=row.get("attribution", ""),
                           reason=("Planning/development signal" if early else "Building permit signal")
                           + ("; relevant mechanical/industrial keyword" if relevant else ""),
                           verification_required=TASK, procurement_state="UNVERIFIED"))
    return sorted(result, key=lambda r: (-r["score"], r["source_event_date"], r["record_id"]))


def write_queue(path, rows):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for i, row in enumerate(rows, 1):
            values = {k: clean(dict(row, priority=i).get(k)) for k in FIELDS}
            writer.writerow({k: "'" + v if v.startswith(("=", "+", "-", "@")) else v for k, v in values.items()})
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_current(status, today):
    from zoneinfo import ZoneInfo
    observed = dt.datetime.fromisoformat(status["observed_at"])
    if observed.tzinfo is None or observed.astimezone(ZoneInfo("America/Edmonton")).date() != today:
        raise ValueError("Snapshot not collected on current Alberta date")


def run(output, today, limit=50, municipal_dirs=None, major_dir=None):
    output.mkdir(parents=True, exist_ok=True)
    major_dir = major_dir or output
    municipal_dirs = municipal_dirs or [output]
    major, municipal, errors = [], [], []
    try:
        status = load(major_dir / "ALBERTA_MAJOR_PROJECTS_STATUS.json")
        require_current(status, today)
        if status.get("status") != "OK":
            raise ValueError("Major snapshot not current/valid")
        major = major_queue(load(major_dir / "ALBERTA_MAJOR_PROJECTS_REVIEW.json"))
    except Exception as error:
        errors.append("major: " + str(error))
    seen_sources = set()
    for folder in municipal_dirs:
        try:
            status = load(folder / "ALBERTA_STATUS.json")
            require_current(status, today)
            sources = {s["source"] for s in status["source_status"]}
            if sources & seen_sources:
                raise ValueError("Duplicate source in supplied snapshots")
            seen_sources.update(sources)
            allowed = {s["source"] for s in status["source_status"] if s["status"] == "OK"}
            errors.extend("municipal source failed: " + key for key in sorted(sources - allowed))
            with (folder / "ALBERTA_FIVE_DAY_REVIEW.csv").open(encoding="utf-8-sig", newline="") as f:
                municipal.extend(municipal_queue(csv.DictReader(f), allowed, today))
        except Exception as error:
            errors.append("municipal: " + str(error))
    municipal.sort(key=lambda r: (-r["score"], -dt.date.fromisoformat(r["source_event_date"]).toordinal(), r["record_id"]))
    write_queue(output / "ALBERTA_MAJOR_RESEARCH_TOP50.csv", major[:limit])
    write_queue(output / "ALBERTA_MUNICIPAL_RESEARCH_QUEUE.csv", municipal)
    report = dict(status="PARTIAL" if errors else "OK", errors=errors,
                  municipal_candidates=len(municipal), major_candidates=len(major),
                  major_shortlist=min(len(major),limit),
                  major_shortlist_sectors=dict(Counter(r["sector"] for r in major[:limit])),
                  verified_buyer_ready=0, publication=False)
    save_json(output / "ALBERTA_RESEARCH_QUEUE_STATUS.json", report)
    return report


def main():
    from zoneinfo import ZoneInfo
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--municipal-dir", action="append", type=Path)
    parser.add_argument("--major-dir", type=Path)
    args = parser.parse_args()
    report = run(args.output, dt.datetime.now(ZoneInfo("America/Edmonton")).date(),
                 municipal_dirs=args.municipal_dir, major_dir=args.major_dir)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
