"""Isolated Windsor planning research pilot; meeting dates are not publication dates."""
import argparse
import datetime as dt
import json
import re
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

from gta_alberta_municipal_pilot import check_robots, read_response, save_json, clean, COMMERCIAL, RESIDENTIAL
from gta_windsor_open_data_diagnostic import BASE, HOST, LICENCE, LAYERS

SELECT = {
    16: ("OBJECTID", "parent_folder_id", "application_number", "application_description",
         "property_id",
         "application_type", "meeting_date", "committee_decision"),
    17: ("OBJECTID", "parent_folder_id", "primary_address", "meeting_date"),
}


def day(value):
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return dt.date.fromisoformat(value).isoformat()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).astimezone(
            ZoneInfo("America/Toronto")).date().isoformat()
    return ""


def folder(value):
    s = clean(value)
    return str(int(s)) if re.fullmatch(r"[0-9]{1,18}", s) else ""


def fetch_layer(ident, download=read_response, robots=check_robots):
    url = BASE + "/" + str(ident)
    robots(HOST, (url, url + "/query"))
    meta = json.loads(download(url, params={"f": "json"}))
    name, required = LAYERS[ident]
    fields = {f.get("name"): f.get("type") for f in meta.get("fields", [])}
    if (meta.get("id") != ident or meta.get("name") != name or not required.issubset(fields) or not set(SELECT[ident]).issubset(fields)
            or not meta.get("advancedQueryCapabilities", {}).get("supportsPagination")):
        raise ValueError("Windsor schema or pagination mismatch")
    ref = meta.get("dateFieldsTimeReference") or {}
    if ref.get("timeZone") != "Eastern Standard Time" or ref.get("respectsDaylightSaving") is not True:
        raise ValueError("Windsor date reference changed")
    count_params = {"f": "json", "where": "1=1", "returnCountOnly": "true", "returnGeometry": "false"}
    def count():
        n = json.loads(download(url + "/query", params=count_params)).get("count")
        if type(n) is not int or n < 0 or n > 15000:
            raise ValueError("Invalid or excessive Windsor source count")
        return n
    expected = count()
    rows, seen = [], set()
    for offset in range(0, expected, 500):
        params = dict(f="json", where="1=1", outFields=",".join(SELECT[ident]), returnGeometry="false",
                      orderByFields="OBJECTID ASC", resultOffset=offset, resultRecordCount=500)
        result = json.loads(download(url + "/query", params=params))
        batch = result.get("features")
        if not isinstance(batch, list) or len(batch) != min(500, expected-offset):
            raise ValueError("Incomplete Windsor page")
        for feature in batch:
            a = feature.get("attributes", {})
            if set(a) != set(SELECT[ident]) or not isinstance(a["OBJECTID"], int) or a["OBJECTID"] in seen:
                raise ValueError("Unexpected fields or duplicate identity")
            seen.add(a["OBJECTID"])
            rows.append(a)
    if len(rows) != expected or count() != expected:
        raise ValueError("Windsor snapshot changed during collection")
    return rows


def research(planning, addresses):
    index = defaultdict(set)
    for a in addresses:
        key = (folder(a["parent_folder_id"]), day(a["meeting_date"]))
        addr = clean(a["primary_address"])
        if all(key) and addr:
            index[key].add(addr)
    groups = defaultdict(list)
    for row in planning:
        number = clean(row["application_number"])
        if number:
            groups[number].append(row)
    result = []
    for number, rows in sorted(groups.items()):
        # Hold repeated file IDs with conflicting source content rather than inventing a canonical row.
        variants = {tuple(clean(r.get(k)) for k in SELECT[16] if k != "OBJECTID") for r in rows}
        if len(variants) != 1:
            continue
        row = rows[0]
        desc = clean(row["application_description"])
        category = clean(row["application_type"])
        if not COMMERCIAL.search(desc + " " + category) or RESIDENTIAL.search(desc + " " + category):
            continue
        meeting = day(row["meeting_date"])
        f = folder(row["parent_folder_id"])
        matches = index.get((f, meeting), set()) if f and meeting else set()
        address = next(iter(matches)) if len(matches) == 1 else ""
        result.append(dict(source="windsor_open_planning", record_id=number, city="Windsor",
                           property_id_candidate=folder(row.get("property_id")),
                           description=desc, category=category, meeting_date=meeting,
                           source_publication_date="", address=address,
                           address_status="FOLDER_AND_MEETING_MATCH_REVIEW_REQUIRED" if address else
                                          "AMBIGUOUS_OR_MISSING_ADDRESS",
                           decision=clean(row["committee_decision"]), source_url=BASE+"/16",
                           address_source_url=BASE+"/17" if address else "", licence_url=LICENCE,
                           attribution="Contains information licensed under the Open Government Licence – City of Windsor.",
                           procurement_state="UNVERIFIED", publication=False))
    return result


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    status = output / "WINDSOR_OPEN_DATA_STATUS.json"
    try:
        planning, addresses = fetch_layer(16), fetch_layer(17)
        rows = research(planning, addresses)
        report = dict(status="OK", planning_rows=len(planning), address_rows=len(addresses),
                      commercial_candidates=len(rows), address_join_candidates=sum(bool(r["address"]) for r in rows),
                      verified_buyer_ready=0, dated_five_day_candidates=0, publication=False)
        save_json(output / "WINDSOR_OPEN_DATA_RESEARCH.json", rows)
    except Exception as e:
        report = dict(status="FAILED", error=str(e), publication=False, prior_output_not_current=True)
    save_json(status, report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    report = run(p.parse_args().output)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == "OK" else 1)
