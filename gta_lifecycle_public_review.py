"""Offline candidate queue for public-release to internal lifecycle identity review.

No network, no paid AI, no changes to either register, no publication.
A shared source or name is a review signal, never an identity confirmation.
"""
import argparse
import json
import re
from pathlib import Path

from gta_lifecycle_baseline import BASELINE_FILE, read_baseline
from website.validate_public_feed import DATA, validate_publication, record_digest

ROOT = Path(__file__).resolve().parent
STOP = set("the of and inc ltd limited corporation canada canadian ontario project phase expansion development construction equipment manufacturing industrial commercial city region new plant facility program procurement replacement upgrade road water hospital company systems energy stations rail care tower centre center peel environmental assessment".split())


def tokens(value):
    return [x for x in re.findall(r"[a-z0-9]+", str(value or "").casefold()) if x not in STOP and len(x) > 2]


def candidates(records, projects):
    queue = []
    for r in records:
        hay = set(tokens(" ".join(str(r.get(k, "")) for k in ("title", "company", "scope", "address", "source_project_id"))))
        city = set(tokens(r.get("city")))
        matches = []
        for p in projects:
            name = set(tokens(p["name"]))
            location = set(tokens(p.get("location")))
            overlap = (name & hay) - city - location
            same_location = bool(city & location)
            shared_source = r["source_url"] in p.get("source_urls", [])
            # A shared portfolio PDF or a single company token is insufficient.
            if not (shared_source or (same_location and len(overlap) >= 2)):
                continue
            matches.append({"project_id": p["project_id"], "project_name": p["name"],
                            "location": p.get("location"), "shared_terms": sorted(overlap),
                            "location_token_overlap": same_location,
                            "shared_source_url": shared_source,
                            "register_source_urls": p.get("source_urls", []),
                            "qualification": "CANDIDATE_ONLY"})
        matches.sort(key=lambda m: (-int(m["shared_source_url"]), -len(m["shared_terms"]), m["project_id"]))
        queue.append({"record_id": r["id"], "record_digest": record_digest(r),
                      "title": r["title"], "city": r["city"],
                      "source_project_id": r.get("source_project_id"),
                      "source_url": r["source_url"], "source_date": r["source_date"],
                      "candidates": matches, "status": "IDENTITY_REVIEW_REQUIRED" if matches else "UNMATCHED_REVIEW_REQUIRED"})
    return queue


def load_projects(baseline=BASELINE_FILE):
    if baseline.exists():
        _, project_map = read_baseline(baseline)
        base = list(project_map.values())
        coverage = "FULL_BASELINE"
    else:
        base = json.loads((ROOT / "config/lifecycle_50.json").read_text(encoding="utf-8"))
        coverage = "PARTIAL_BASELINE_51_TO_100_UNAVAILABLE"
    expansion = json.loads((ROOT / "config/lifecycle_expansion.json").read_text(encoding="utf-8"))
    rows = base + expansion["projects"]
    if len({p["project_id"] for p in rows}) != len(rows):
        raise ValueError("Duplicate lifecycle identifier")
    # The consolidated master is an identity crosswalk, not a replacement
    # for the private historical dossiers. Keep original evidence unchanged.
    master = ROOT / "editorial/lifecycle-master-register.json"
    if master.is_file():
        rows, coverage = extend_with_master(rows, coverage, master)
    return rows, coverage


def extend_with_master(rows, coverage, master):
    payload = json.loads(Path(master).read_text(encoding="utf-8-sig"))
    identities = payload.get("projects")
    if not isinstance(identities, list) or not identities:
        raise ValueError("INVALID_MASTER_IDENTITY_REGISTER")
    seen = set()
    indexed = {p["project_id"]: p for p in rows}
    combined = list(rows)
    for row in identities:
        pid = row.get("id")
        if (not isinstance(pid, str) or not re.fullmatch(r"LC-[0-9]{3,}", pid)
                or pid in seen or not isinstance(row.get("name"), str)
                or not row["name"].strip() or not isinstance(row.get("location"), str)):
            raise ValueError("INVALID_OR_DUPLICATE_MASTER_IDENTITY")
        seen.add(pid)
        if pid not in indexed:
            combined.append({"project_id": pid, "name": row["name"],
                             "location": row["location"], "source_urls": [],
                             "identity_only": True})
    return combined, coverage + "_PLUS_CONSOLIDATED_IDENTITY_CROSSWALK"


def build_payload():
    validate_publication()
    feed = json.loads(DATA.read_text(encoding="utf-8-sig"))
    projects, coverage = load_projects()
    rows = candidates(feed["records"], projects)
    return {"schema": 1, "qualification": "INTERNAL_REVIEW_ONLY",
            "published_on": feed["published_on"], "baseline_coverage": coverage,
            "registry_count": len(projects), "record_count": len(rows),
            "candidate_record_count": sum(bool(r["candidates"]) for r in rows),
            "records": rows}


def write_review(output):
    payload = build_payload()
    target = Path(output).resolve()
    if target.is_relative_to((ROOT / "website").resolve()) or target.exists():
        raise ValueError("Choose a new output path outside the public website")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    return {k:v for k,v in payload.items() if k != "records"}


def run_daily(results):
    import datetime as dt
    from uuid import uuid4
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    filename = "public_lifecycle_candidates_" + stamp + "_" + uuid4().hex[:8] + ".json"
    target = Path(results) / "PROJECT_LIFECYCLE_REVIEW" / filename
    summary = write_review(target)
    return dict(summary, status="REVIEW_QUEUE_READY", output=filename,
                publication=False, outreach_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(write_review(args.output)))


if __name__ == "__main__":
    main()
