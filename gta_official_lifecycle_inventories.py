"""Five official project inventories: isolated Ontario research queue, never publication."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
REGISTER = ROOT / "editorial/lifecycle-master-register.json"
UA = "ComIntel-Official-Inventory-Research/1.0"
LIMIT = 25 * 1024 * 1024
CKAN = "https://data.ontario.ca/api/3/action/resource_show?id=35dc5416-2b86-4a79-b3e6-acbfe004c81a"
SOURCES = {
    "ontario_builds": ("csv", "https://data.ontario.ca/dataset/aefd72d3-f67c-44ed-b017-b74e7ecd9258/resource/35dc5416-2b86-4a79-b3e6-acbfe004c81a", CKAN),
    "federal_major_projects": ("xlsx", "https://open.canada.ca/data/en/dataset/f5f2db55-31e4-42fb-8c73-23e1c44de9b2", "https://ftp.maps.canada.ca/pub/nrcan_rncan/Natural-resources_Ressources-naturelles/major_projects_inventory/MPI_2025_Active_Projects_en.xlsx"),
    "health_safety_water": ("html", "https://news.ontario.ca/en/backgrounder/1007451/municipal-housing-infrastructure-program-health-and-safety-water-stream", None),
    "housing_water": ("html", "https://news.ontario.ca/en/backgrounder/1006495/housing-enabling-water-systems-fund-projects", None),
    "critical_minerals": ("html", "https://natural-resources.canada.ca/minerals-mining/critical-minerals-canada/canadas-critical-minerals-project-showcase", None),
}
HOSTS = {"data.ontario.ca", "ftp.maps.canada.ca", "news.ontario.ca",
         "natural-resources.canada.ca"}
COLS = ("source", "source_url", "snapshot_sha256", "source_row_sha256",
        "project", "location", "source_status", "source_budget_or_funding",
        "description", "observation_date", "identity_review", "possible_lifecycle_ids",
        "buyer_verified", "open_supplier_package_verified", "publication_approved")

def norm(v):
    return re.sub(r"[^a-z0-9]+", " ", str(v or "").casefold()).strip()

def clean(v):
    return str(v if v is not None else "").strip()

def checked_url(url):
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname not in HOSTS or p.username or p.password:
        raise ValueError("UNAPPROVED_HOST")
    return url

def fetch(url):
    # No redirect to unapproved hosts, no bypass, bounded response and timeout.
    for _ in range(4):
        checked_url(url)
        with requests.get(url, headers={"User-Agent": UA}, timeout=(10, 30),
                          stream=True, allow_redirects=False) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers["Location"])
                continue
            r.raise_for_status()
            parts, size = [], 0
            for chunk in r.iter_content(65536):
                size += len(chunk)
                if size > LIMIT:
                    raise ValueError("RESPONSE_TOO_LARGE")
                parts.append(chunk)
            return b"".join(parts)
    raise ValueError("TOO_MANY_REDIRECTS")

def get_source(key, input_dir, getter=fetch):
    kind, evidence, url = SOURCES[key]
    local = input_dir / (key + "." + kind)
    if local.is_file():
        if local.is_symlink() or local.stat().st_size > LIMIT:
            raise ValueError("UNSAFE_MANUAL_SNAPSHOT")
        return local.read_bytes(), "OPERATOR_SAVED_SNAPSHOT"
    if kind == "html":
        # Table pages are held until the publisher allows a normal retrieval.
        # Respect robots; a JS-only or challenge page is not a successful import.
        p = urlsplit(evidence)
        parser = RobotFileParser()
        parser.parse(getter(p.scheme + "://" + p.netloc + "/robots.txt").decode("utf-8").splitlines())
        if not parser.can_fetch(UA, evidence):
            raise ValueError("ROBOTS_DISALLOWED")
        return getter(evidence), "OFFICIAL_PAGE"
    if key == "ontario_builds":
        meta = json.loads(getter(url))
        if not meta.get("success") or meta["result"].get("id") != "35dc5416-2b86-4a79-b3e6-acbfe004c81a":
            raise ValueError("CKAN_RESOURCE_ID_MISMATCH")
        url = checked_url(meta["result"]["url"])
        if str(meta["result"].get("format", "")).casefold() not in ("csv", "application/csv", "text/csv"):
            raise ValueError("CKAN_FORMAT_CHANGED")
    return getter(url), "OFFICIAL_DOWNLOAD"

TITLE = {"project", "project name", "project title", "project title project", "name of project"}
PLACE = {"community", "municipality", "municipality name", "location", "project location", "city", "area"}
PROVINCE = {"province", "province territory", "province or territory", "province territories", "province s territory ies", "province territory location", "province s territory s"}
STATUS = {"status", "project status", "stage", "project stage", "development stage"}
BUDGET = {"estimated total budget", "provincial funding", "capital cost", "project value", "estimated capital cost", "capital investment", "investment"}
DESCRIPTION = {"description", "project description", "scope", "commodity", "mineral", "critical mineral"}

def table_records(rows, key):
    national = key in ("federal_major_projects", "critical_minerals")
    for i, header in enumerate(rows[:40]):
        names = [norm(x) for x in header]
        if not set(names) & TITLE or (national and not set(names) & PROVINCE) or (not national and not set(names) & PLACE):
            continue
        result = []
        def field(row, aliases):
            return next((clean(row[j]) for j, h in enumerate(names) if h in aliases and j < len(row) and clean(row[j])), "")
        for row in rows[i+1:]:
            title, place = field(row, TITLE), field(row, PLACE)
            province = field(row, PROVINCE)
            if national and norm(province) not in {"ontario", "on"}:
                continue  # ambiguous multi-province projects need manual review
            if not title or norm(title) in TITLE or norm(title).startswith(("total ", "note ", "source ")):
                continue
            if not national and not place:
                continue
            result.append({"project": title, "location": place or "Ontario (site unconfirmed)",
                           "source_status": field(row, STATUS),
                           "source_budget_or_funding": field(row, BUDGET),
                           "description": field(row, DESCRIPTION),
                           "row_hash": hashlib.sha256(json.dumps([clean(x) for x in row], ensure_ascii=False).encode()).hexdigest()})
        return result
    return None

def parse(data, key):
    kind = SOURCES[key][0]
    if kind == "csv":
        tables = [list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))]
    elif kind == "xlsx":
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            tables = [list(ws.values) for ws in wb.worksheets]
        finally:
            wb.close()
    else:
        soup = BeautifulSoup(data, "html.parser")
        tables = [[[cell.get_text(" ", strip=True) for cell in tr.find_all(["th", "td"])]
                   for tr in table.find_all("tr")] for table in soup.find_all("table")]
    rows, seen = [], set()
    for table in tables:
        matched = table_records(table, key)
        for r in matched or []:
            if r["row_hash"] not in seen:
                seen.add(r["row_hash"])
                rows.append(r)
    if not rows:
        raise ValueError("EMPTY_OR_UNRECOGNIZED_ON_TARIO_TABLE")
    return rows

def reconcile(row, projects):
    name, location = norm(row["project"]), norm(row["location"])
    exact, possible = [], []
    tokens = set(name.split()) - {"project", "the", "of", "and", "phase", "city", "town", "new"}
    for p in projects:
        other, loc = norm(p["name"]), norm(p["location"])
        if name == other and location == loc:
            exact.append(p["id"])
        else:
            ot = set(other.split()) - {"project", "the", "of", "and", "phase", "city", "town", "new"}
            if name == other or (len(tokens & ot) >= 2 and len(tokens & ot) / max(1, len(tokens | ot)) >= .5):
                possible.append(p["id"])
    ids = sorted(set(exact + possible))
    return ("EXACT_TEXT_MATCH_REVIEW" if exact else "POSSIBLE_MATCH_REVIEW" if ids
            else "UNMATCHED_TEXT_REVIEW_NOT_CONFIRMED_NEW"), ";".join(ids)

def atomic(path, content):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(content)
    tmp.replace(path)

def run(results, input_dir=None, getter=fetch, register=REGISTER):
    results = Path(results)
    if not results.is_dir():
        raise FileNotFoundError("EXISTING_RESULTS_REQUIRED")
    input_dir = Path(input_dir) if input_dir else results / "OFFICIAL_INVENTORY_INPUTS"
    projects = json.loads(Path(register).read_text(encoding="utf-8"))["projects"]
    dest = results / "OFFICIAL_LIFECYCLE_INVENTORIES"
    dest.mkdir(exist_ok=True)
    rows, status = [], {}
    day = dt.date.today().isoformat()
    for key, (_, evidence, _) in SOURCES.items():
        try:
            data, mode = get_source(key, input_dir, getter)
            snapshot = hashlib.sha256(data).hexdigest()
            parsed = parse(data, key)
            # Retain dated evidence hash and raw snapshot; do not delete old versions.
            extension = SOURCES[key][0]
            atomic(dest / (key + "-" + snapshot + "." + extension), data)
            for row in parsed:
                state, ids = reconcile(row, projects)
                rows.append({"source": key, "source_url": evidence,
                             "snapshot_sha256": snapshot, "source_row_sha256": row["row_hash"],
                             **{k: row[k] for k in ("project", "location", "source_status", "source_budget_or_funding", "description")},
                             "observation_date": day, "identity_review": state,
                             "possible_lifecycle_ids": ids, "buyer_verified": False,
                             "open_supplier_package_verified": False, "publication_approved": False})
            status[key] = {"status": "RESEARCH_ROWS_IMPORTED", "rows": len(parsed),
                           "mode": mode, "snapshot_sha256": snapshot}
        except Exception as exc:
            status[key] = {"status": "HELD_NO_CURRENT_IMPORT", "rows": 0,
                           "reason": type(exc).__name__ + ": " + str(exc)[:200]}
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=COLS)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: "'" + str(v) if str(v).lstrip().startswith(("=", "+", "-", "@")) else v for k, v in r.items()})
    atomic(dest / "CANDIDATE_REVIEW.csv", buf.getvalue().encode("utf-8-sig"))
    summary = {"status": "REVIEW_ONLY" if all(v["rows"] for v in status.values()) else "PARTIAL_REVIEW_ONLY",
               "as_of": day, "sources": status, "source_rows": len(rows),
               "registered_identities": len(projects), "new_projects_confirmed": 0,
               "warning": "Source rows may overlap each other or the register. Observation is not publication, funding is not procurement, and source status may be historical."}
    atomic(dest / "STATUS.json", json.dumps(summary, indent=2).encode())
    return summary

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", required=True)
    p.add_argument("--input-dir")
    a = p.parse_args()
    report = run(a.results, a.input_dir)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == "REVIEW_ONLY" else 2)
