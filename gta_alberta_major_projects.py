"""Alberta major projects lifecycle snapshot, separate from dated municipal leads."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
from collections import Counter
from pathlib import Path
import json

from gta_alberta_municipal_pilot import check_robots, read_response, save_json, clean, fingerprint
from gta_alberta_csv_diagnostic import SOURCES

URL = next(url for key, host, url in SOURCES if key == "alberta_major_projects")
FIELDS = ("ID", "Name", "Sector", "From Municipality", "To Municipality", "Location",
          "Cost", "Stage", "Schedule", "Website", "Developer", "Recently Added",
          "Construction Contractor")
SOURCE = "https://majorprojects.alberta.ca/"
ATTRIBUTION = "Contains information licensed under the Open Government Licence – Alberta."
LICENCE = "https://open.alberta.ca/licence"
METHODOLOGY = "https://majorprojects.alberta.ca/methodology"


def parse(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if not set(FIELDS).issubset(reader.fieldnames or ()) or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("Major projects schema mismatch")
    result = {}
    for item in reader:
        if None in item or any(item.get(k) is None for k in FIELDS):
            raise ValueError("Malformed project row")
        row = {key: clean(item[key]) for key in FIELDS}
        ident = row["ID"]
        if not ident or not row["Name"] or not row["Stage"] or ident in result:
            raise ValueError("Missing or duplicate project identity")
        stage = row["Stage"].casefold()
        sector = row["Sector"].casefold()
        review = stage in ("announced", "proposed", "under construction") and sector not in ("residential",)
        result[ident] = dict(project_id=ident, project_name=row["Name"], sector=row["Sector"],
                             municipality=row["From Municipality"], to_municipality=row["To Municipality"],
                             location_raw=row["Location"], estimated_cost_raw=row["Cost"],
                             cost_basis="publisher estimate; methodology states millions; raw format retained",
                             stage=row["Stage"], schedule_raw=row["Schedule"],
                             publisher_recently_added_raw=row["Recently Added"],
                             developer_hint=row["Developer"], contractor_hint=row["Construction Contractor"],
                             website_hint=row["Website"], source_url=SOURCE, data_url=URL,
                             licence_url=LICENCE, attribution=ATTRIBUTION, methodology_url=METHODOLOGY,
                             review_candidate=review, source_event_date="",
                             procurement_state="UNVERIFIED")
    if not result:
        raise ValueError("Empty inventory")
    return result


def compare(rows, previous, observed):
    old = previous or {}
    output = {}
    for key, row in rows.items():
        digest = fingerprint(row)
        before = old.get(key)
        change = ("BASELINE" if previous is None else "NEWLY_OBSERVED" if before is None else
                  "CHANGED" if before["fingerprint"] != digest else "UNCHANGED")
        output[key] = dict(row, fingerprint=digest, change=change,
                           first_observed_at=before["first_observed_at"] if before else observed,
                           observed_at=observed)
    return output


def run(output, download=read_response, robots=check_robots):
    output.mkdir(parents=True, exist_ok=True)
    state = output / "ALBERTA_MAJOR_PROJECTS_STATE.json"
    status = output / "ALBERTA_MAJOR_PROJECTS_STATUS.json"
    observed = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        robots("https://open.alberta.ca", (URL,))
        rows = parse(download(URL, max_bytes=32_000_000))
        old = json.loads(state.read_text(encoding="utf-8")) if state.exists() else None
        records = compare(rows, old, observed)
        candidates = [v for v in records.values() if v["review_candidate"]]
        report = dict(status="OK", records=len(records), candidates=len(candidates),
                      stages=dict(Counter(v["stage"] for v in records.values())),
                      sectors=dict(Counter(v["sector"] for v in records.values())),
                      review_stages=dict(Counter(v["stage"] for v in candidates)),
                      changes=dict(Counter(v["change"] for v in records.values())),
                      missing_from_current_snapshot=len(set(old or {}) - set(records)),
                      observed_at=observed, dated_five_day_candidates=0,
                      verified_buyer_ready=0, publication=False)
        save_json(state, records)
        save_json(output / "ALBERTA_MAJOR_PROJECTS_REVIEW.json", candidates)
    except Exception as error:
        report = dict(status="FAILED", error=str(error), observed_at=observed,
                      previous_state_preserved=True, publication=False)
        # Prior review remains in place but explicit status invalidates it for this run.
    save_json(status, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.output)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
