"""Alberta municipal intake pilot. Internal review only; no publication or AI calls."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests

AGENT = "ComIntel-Alberta-Pilot/1.0"
CAL_LIC = "https://data.calgary.ca/stories/s/u45n-7awa/"
EDM_LIC = "https://www.edmonton.ca/sites/default/files/public-files/documents/Web-version2.1-OpenDataAgreement.pdf"
RED_LIC = "https://data.reddeer.ca/about"
RED_CSV = "https://data.reddeer.ca/datasets/buildingpermits/download/csv"
RED_META = "https://data.reddeer.ca/api/datasets/building-permits/metadata"
LETH_LIC = "https://opendata.lethbridge.ca/pages/open-data-license"
SOURCES = (
    dict(key="calgary_development", city="Calgary", host="data.calgary.ca", dataset="6933-unw5",
         id="permitnum", date="applieddate", event="application_date", desc="description", address="address",
         status="statuscurrent", category=("category", "proposedusedescription"), licence=CAL_LIC),
    dict(key="calgary_land_use", city="Calgary", host="data.calgary.ca", dataset="33vi-ew4s",
         id="permitnum", date="applieddate", event="land_use_application_date", desc="description",
         address="address", status="statuscurrent", category=("permittype", "proposedlud"),
         licence=CAL_LIC),
    dict(key="calgary_building", city="Calgary", host="data.calgary.ca", dataset="c2es-76ed",
         id="permitnum", date="applieddate", event="application_date", desc="description", address="originaladdress",
         status="statuscurrent", category=("permitclass", "permitclassgroup", "workclass"), value="estprojectcost",
         licence=CAL_LIC),
    dict(key="edmonton_development", city="Edmonton", host="data.edmonton.ca", dataset="q4gd-6q9r",
         id="city_file_number", date="permit_date", event="approval_date", desc="description_of_development",
         address="address", status="status", category=("permit_type", "neighbourhood_classification"), licence=EDM_LIC),
    dict(key="edmonton_building", city="Edmonton", host="data.edmonton.ca", dataset="24uj-dj8v",
         id="row_id", date="issue_date", event="issue_date", desc="job_description", address="address",
         category=("job_category", "building_type", "work_type"), value="construction_value", licence=EDM_LIC),
    dict(key="lethbridge_development", city="Lethbridge", host="gis.lethbridge.ca", dataset="DevelopmentPermits",
         id="FOLDERNUMBER", date="APPLICATIONDATE", event="application_date", desc="REPORTCODE",
         address="ADDRESS", status="FOLDERSTATUS", category=("FOLDERTYPE", "REPORTCODE"),
         licence=LETH_LIC, kind="lethbridge_csv",
         source_url="https://gis.lethbridge.ca/OpenData/DataSets/DevelopmentPermits.csv"),
    dict(key="lethbridge_building", city="Lethbridge", host="gis.lethbridge.ca", dataset="BuildingPermits",
         id="FOLDERNUMBER", date="APPLICATIONDATE", event="application_date", desc="STATSCANADABUILDINGCODEDESC",
         address="ADDRESS", status="FOLDERSTATUS", category=("STATSCANADABUILDINGCODEDESC", "STATSCANADAWORKCODEDESC"),
         value="CONSTRUCTIONVALUE", licence=LETH_LIC, kind="lethbridge_csv",
         source_url="https://gis.lethbridge.ca/OpenData/DataSets/BuildingPermits.csv"),
    dict(key="red_deer_building", city="Red Deer", host="data.reddeer.ca", dataset="buildingpermits",
         id="PermitNumber", date="PermitDate", event="issue_date", desc="Description", address="ADDRESS",
         status="STATUS", category=("Type", "SubType"), value="Value", licence=RED_LIC,
         kind="red_deer_csv", source_url="https://data.reddeer.ca/buildingpermits"),
)
COMMERCIAL = re.compile(r"\b(industrial|commercial|warehouse|manufactur\w*|factory|processing plant|"
                        r"office|retail|restaurant|hotel|hospital|school|institutional|data cent(?:er|re)|"
                        r"distribution cent(?:er|re)|refrigeration|cold storage|workshop|pumping station|"
                        r"wastewater|mechanical room|shopping cent(?:er|re))\b", re.I)
RESIDENTIAL = re.compile(r"\b(single (?:family|detached)|semi.detached|secondary suite|"
                         r"garden suite|residential garage|single dwelling|duplex|house|townhouse|home[- ]based business|personal use only)\b", re.I)
CLOSED = re.compile(r"\b(refused|cancelled|canceled|withdrawn|expired|rejected|completed)\b", re.I)


def clean(value):
    return " ".join(str(value if value is not None else "").split())


def day_of(value):
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def normalize(source, row, today):
    record_id = clean(row.get(source["id"]))
    event_day = day_of(row.get(source["date"]))
    if not record_id or event_day is None or event_day > today:
        raise ValueError("missing identity or invalid source date")
    desc = clean(row.get(source["desc"]))
    category = " | ".join(clean(row.get(k)) for k in source["category"])
    status = clean(row.get(source.get("status", "")))
    searchable = desc + " " + category
    industrial_zoning = source["key"] == "calgary_land_use" and bool(
        re.search(r"(?<![\w-])I-(?:G|H|B|C|E|R)(?![\w-])", clean(row.get("proposedlud")), re.I))
    if not (COMMERCIAL.search(searchable) or industrial_zoning) or RESIDENTIAL.search(searchable):
        return None
    # Only selected commercial records are retained; no applicant names or personal contacts.
    return dict(source=source["key"], city=source["city"], province="AB",
                record_id=record_id, source_date=event_day.isoformat(), date_basis=source["event"],
                description=desc, category=category, address=clean(row.get(source["address"])),
                source_status=status, estimated_value_cad=clean(row.get(source.get("value", ""))),
                source_url=source.get("source_url", f'https://{source["host"]}/d/{source["dataset"]}'),
                licence_url=source["licence"],
                attribution=("Contains information licensed under the Open Government Licence – City of Calgary."
                             if source["city"] == "Calgary" else
                             "Contains information licensed under the Open Government Licence – The City of Red Deer"
                             if source["city"] == "Red Deer" else
                             "Contains information licensed under the City of Lethbridge - Open Data License."
                             if source["city"] == "Lethbridge" else
                             "City of Edmonton Open Data; subject to City of Edmonton Open Data Terms of Use."),
                procurement_state="UNVERIFIED", eligible_for_review=not bool(CLOSED.search(status)))


def checked_redirect(url, location):
    target = urljoin(url, location or "")
    src, dst = urlsplit(url), urlsplit(target)
    if (not location or dst.scheme != "https" or dst.netloc != src.netloc
            or dst.username or dst.password or dst.fragment or target == url):
        raise ValueError("redirect outside approved official origin or invalid redirect")
    return target


def read_response(url, *, params=None, max_bytes=4_000_000, allow_missing=False,
                  same_host_redirect=False):
    # Retry only transient transport failures, once. Never retry access restrictions.
    for attempt in range(2):
        current = url
        try:
            for hop in range(3):
                with requests.get(current, params=params if hop == 0 else None,
                                  headers={"User-Agent": AGENT}, timeout=(8, 35),
                                  stream=True, allow_redirects=False) as response:
                    if allow_missing and response.status_code == 404:
                        return None
                    if same_host_redirect and response.status_code in (301, 302, 303, 307, 308):
                        target = checked_redirect(current, response.headers.get("Location"))
                        check_robots("https://" + urlsplit(target).netloc, (target,))
                        current = target
                        continue
                    if response.status_code != 200:
                        raise ValueError(f"HTTP_{response.status_code}")
                    data = bytearray()
                    for chunk in response.iter_content(65536):
                        data.extend(chunk)
                        if len(data) > max_bytes:
                            raise ValueError("response size limit")
                    return bytes(data)
            raise ValueError("redirect hop limit")
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if attempt:
                raise
            time.sleep(2)


def check_robots(base, urls):
    robots = read_response(base + "/robots.txt", max_bytes=250_000, allow_missing=True)
    if robots is not None:
        parser = RobotFileParser()
        parser.parse(robots.decode("utf-8", errors="strict").splitlines())
        if not all(parser.can_fetch(AGENT, url) for url in urls):
            raise ValueError("robots restriction")


def csv_day_candidates(value):
    """Return possible calendar dates; never silently assume slash date order."""
    token = clean(value)
    iso = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[ T].*)?", token)
    if iso:
        try:
            return {"YMD": dt.date(*map(int, iso.groups()))}
        except ValueError:
            return {}
    slash = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?:[ T].*)?", token)
    if slash:
        a, b, year = map(int, slash.groups())
        possible = {}
        for order, month, day in (("MDY", a, b), ("DMY", b, a)):
            try:
                possible[order] = dt.date(year, month, day)
            except ValueError:
                pass
        return possible
    for fmt in ("%d-%b-%Y", "%d %b %Y", "%b %d %Y", "%B %d, %Y"):
        try:
            return {"TEXT": dt.datetime.strptime(token, fmt).date()}
        except ValueError:
            pass
    return {}


def resolved_csv_dates(values):
    possible = [csv_day_candidates(v) for v in values]
    if any(not p for p in possible):
        # Date fields only; emit the pattern, not any property or other row content.
        invalid = next(clean(v) for v, p in zip(values, possible) if not p)
        raise ValueError("unsupported CSV date pattern: " + re.sub(r"\d", "0", invalid)[:60])
    slash = [p for p in possible if set(p) & {"MDY", "DMY"}]
    orders = {"MDY", "DMY"}
    for p in slash:
        orders &= set(p)
    if slash and not orders:
        raise ValueError("conflicting slash date order")
    if slash and len(orders) > 1 and any(len(set(p.values())) > 1 for p in slash):
        raise ValueError("ambiguous slash date order; source documentation required")
    order = sorted(orders)[0] if orders else None
    return [p[order] if order in p else next(iter(p.values())) for p in possible]


def parse_red_deer_csv(raw, start):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    required = {"PermitNumber", "PermitDate", "Description", "ADDRESS", "STATUS", "Type", "SubType", "Value"}
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError("Red Deer CSV schema drift; recognized header names: " + repr([h for h in (reader.fieldnames or []) if re.fullmatch(r"[A-Za-z][A-Za-z0-9_ ]{0,63}", h)][:50]))
    items = [{k: item.get(k) for k in required} for item in reader]
    dates = resolved_csv_dates([item["PermitDate"] for item in items])
    rows = []
    seen = set()
    for item, date in zip(items, dates):
        if date < start:
            continue
        key = clean(item.get("PermitNumber"))
        if not key or key in seen:
            raise ValueError("Red Deer missing/duplicate permit identity")
        seen.add(key)
        rows.append(dict(item, PermitDate=date.isoformat()))
    return rows


def fetch_red_deer(source, start):
    try:
        check_robots("https://data.reddeer.ca", (RED_META, RED_CSV))
    except Exception as error:
        raise ValueError(f"RED_DEER_ROBOTS: {error}") from error
    try:
        meta = json.loads(read_response(RED_META, max_bytes=250_000))
        if meta.get("name") != "Building Permits" or meta.get("geographicAreaCovered") != "Red Deer":
            raise ValueError("Red Deer metadata identity mismatch")
    except Exception as error:
        raise ValueError(f"RED_DEER_METADATA: {error}") from error
    try:
        raw = read_response(RED_CSV, max_bytes=32_000_000, same_host_redirect=True)
        return parse_red_deer_csv(raw, start)
    except Exception as error:
        raise ValueError(f"RED_DEER_CSV: {error}") from error


def parse_lethbridge(source, raw, start):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    fields = set((source["id"], source["date"], source["desc"], source["address"],
                  source["status"], *source["category"], *([source["value"]] if "value" in source else [])))
    if not fields.issubset(reader.fieldnames or ()):
        raise ValueError("Lethbridge schema drift")
    items = [{k: clean(item.get(k)) for k in fields} for item in reader]
    dates = resolved_csv_dates([item[source["date"]] for item in items])
    rows = {}
    for row, date in zip(items, dates):
        if date < start:
            continue
        row[source["date"]] = date.isoformat()
        key = row[source["id"]]
        if not key:
            raise ValueError("missing folder identity")
        if key in rows and rows[key] != row:
            raise ValueError("conflicting duplicate Lethbridge folder; review identity")
        rows[key] = row
    return list(rows.values())


def fetch_rows(source, start, page_size=500, max_pages=60):
    if source.get("kind") == "lethbridge_csv":
        url = source["source_url"]
        check_robots("https://gis.lethbridge.ca", (url,))
        return parse_lethbridge(source, read_response(url, max_bytes=32_000_000), start)
    if source.get("kind") == "red_deer_csv":
        return fetch_red_deer(source, start)
    if source["key"] == "edmonton_building":
        page_size = min(page_size, 250)
    base = "https://" + source["host"]
    endpoint = base + "/resource/" + source["dataset"] + ".json"
    meta_url = base + "/api/views/" + source["dataset"] + ".json"
    check_robots(base, (endpoint, meta_url))
    meta = json.loads(read_response(meta_url))
    if meta.get("id") != source["dataset"]:
        raise ValueError("dataset identity mismatch")
    fields = sorted(set((source["id"], source["date"], source["desc"], source["address"],
                         *source["category"], *[source[k] for k in ("status", "value") if k in source])))
    if not set(fields).issubset({c.get("fieldName") for c in meta.get("columns", [])}):
        raise ValueError("schema drift or missing required fields")
    # Publisher metadata and licence links are retained for separate editorial rights review.
    seen = set()
    rows = []
    for page in range(max_pages):
        params = {"$select": ",".join(fields), "$where": f'{source["date"]} >= "{start.isoformat()}T00:00:00"'.replace('"', "'"),
                  "$order": f'{source["date"]} ASC,{source["id"]} ASC,:id ASC',
                  "$limit": page_size, "$offset": page * page_size}
        batch = json.loads(read_response(endpoint, params=params))
        if not isinstance(batch, list) or len(batch) > page_size:
            raise ValueError("invalid page")
        for row in batch:
            if not isinstance(row, dict):
                raise ValueError("invalid record")
            key = clean(row.get(source["id"]))
            if not key or key in seen:
                raise ValueError("missing or duplicate identity; source requires review")
            seen.add(key)
            rows.append(row)
        if len(batch) < page_size:
            return rows
    raise ValueError("pagination cap reached; incomplete snapshot")


def fingerprint(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def process(source, raw, previous, today, observed):
    records, review = {}, []
    first_run = previous is None
    prior = previous or {}
    for item in raw:
        row = normalize(source, item, today)
        if row is None:
            continue
        key = row["record_id"]
        if key in records:
            raise ValueError("duplicate normalized identity")
        digest = fingerprint(row)
        old = prior.get(key)
        change = ("BASELINE" if first_run else "NEWLY_OBSERVED" if old is None else
                  "CHANGED" if old["fingerprint"] != digest else "UNCHANGED")
        record = dict(row, fingerprint=digest, first_observed_at=old["first_observed_at"] if old else observed,
                      observed_at=observed, change=change)
        records[key] = record
        # A recent source event is not a proven first-publication date.
        if row["eligible_for_review"] and 0 <= (today - day_of(row["source_date"])).days <= 4:
            review.append(dict(record, review_state="MANUAL_REVIEW_NOT_BUYER_READY"))
    return records, review


def save_json(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def save_csv(path, rows):
    fields = ["source", "city", "province", "record_id", "source_date", "date_basis",
              "description", "category", "address", "source_status", "estimated_value_cad",
              "source_url", "licence_url", "attribution", "procurement_state",
              "first_observed_at", "observed_at", "change", "review_state"]
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            values = {key: clean(row.get(key)) for key in fields}
            writer.writerow({key: "'" + value if value.startswith(("=", "+", "-", "@")) else value
                             for key, value in values.items()})
    temp.replace(path)


def run(output, today, fetch=fetch_rows, sources=None):
    output.mkdir(parents=True, exist_ok=True)
    observed = dt.datetime.now(dt.timezone.utc).isoformat()
    status, worklist = [], []
    for source in (SOURCES if sources is None else sources):
        state_path = output / (source["key"] + "_state.json")
        try:
            old = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else None
            raw = fetch(source, today - dt.timedelta(days=89))
            records, review = process(source, raw, old, today, observed)
            if old and not raw:
                raise ValueError("unexpected empty snapshot; previous state preserved")
            save_json(state_path, records)
            worklist.extend(review)
            status.append(dict(source=source["key"], status="OK", raw_rows=len(raw),
                               commercial_candidates=len(records), five_day=len(review),
                               baseline=old is None))
        except Exception as error:
            status.append(dict(source=source["key"], status="FAILED", error=str(error),
                               previous_state_preserved=True))
    worklist.sort(key=lambda row: (row["source_date"], row["city"], row["record_id"]), reverse=True)
    save_csv(output / "ALBERTA_FIVE_DAY_REVIEW.csv", worklist)
    save_json(output / "ALBERTA_STATUS.json", dict(observed_at=observed, source_status=status,
                                                   five_day_candidates=len(worklist),
                                                   verified_buyer_ready=0, publication=False))
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", choices=[s["key"] for s in SOURCES], action="append")
    args = parser.parse_args()
    # Alberta local calendar date; timezone data is not guaranteed on Windows, so use UTC
    # with a conservative explicit date override via the library when testing.
    try:
        from zoneinfo import ZoneInfo
        today = dt.datetime.now(ZoneInfo("America/Edmonton")).date()
    except Exception:
        # Alberta uses Mountain time; ask the operator to install tzdata rather than guess.
        parser.error("Alberta timezone unavailable; install tzdata (python -m pip install tzdata)")
    selected = [s for s in SOURCES if s["key"] in args.source] if args.source else None
    status = run(args.output, today, sources=selected)
    print(json.dumps(status, indent=2))
    return 0 if all(s["status"] == "OK" for s in status) else 1


if __name__ == "__main__":
    raise SystemExit(main())
