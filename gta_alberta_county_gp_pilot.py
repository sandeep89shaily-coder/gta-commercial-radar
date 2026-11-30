"""County Grande Prairie permit research, separate from production and public feeds."""
import argparse
import datetime as dt
import json
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

from gta_alberta_municipal_pilot import check_robots, read_response, clean, save_json, COMMERCIAL, RESIDENTIAL
from gta_alberta_county_gp_diagnostic import HOST, LAYER, LICENCE, ATTRIBUTION, validate

SELECT = ("unquieid","ESRI_OID","PermitNumber","Comments","Type","attIssueDate","FULLADDRESS","MUNICIPALITY")
DATE_DOC = "https://developers.arcgis.com/rest/services-reference/enterprise/query-map-service-layer/"


def fetch(today, download=read_response, robots=check_robots):
    robots(HOST,(LAYER,LAYER+"/query"))
    meta = json.loads(download(LAYER,params={"f":"json"}))
    report = validate(meta)
    types = {f.get("name"):f.get("type") for f in meta.get("fields",[])}
    if not report["pagination_supported"]:
        raise ValueError("County pagination unsupported")
    if report["date_reference"] is not None:
        raise ValueError("County explicit date reference requires review: "+repr(report["date_reference"]))
    # Older MapServer versions may omit the reference property entirely.
    # Preserve both UTC and local day and do not publish any date until confirmed.
    if types.get("unquieid") != "esriFieldTypeString" or types.get("ESRI_OID") != "esriFieldTypeOID":
        raise ValueError("County published row keys changed")
    # Esri documents null reference as UTC. Include one extra day so timezone
    # differences do not truncate the intended local lookback.
    start = today-dt.timedelta(days=90)
    where = "attIssueDate >= TIMESTAMP '"+start.isoformat()+" 00:00:00'"
    def count():
        n = json.loads(download(LAYER+"/query",params=dict(f="json",where=where,
                          returnCountOnly="true",returnGeometry="false"))).get("count")
        if type(n) is not int or not 0 <= n <= 10000:
            raise ValueError("Invalid county recent count")
        return n
    expected = count()
    rows, seen = [], {}
    problems = defaultdict(int)
    missing_fields = defaultdict(int)
    for offset in range(0,expected,250):
        params = dict(f="json",where=where,outFields=",".join(SELECT),returnGeometry="false",
                      orderByFields="unquieid ASC,ESRI_OID ASC",resultOffset=offset,resultRecordCount=250)
        result = json.loads(download(LAYER+"/query",params=params))
        batch = result.get("features")
        if not isinstance(batch,list) or len(batch)!=min(250,expected-offset):
            raise ValueError("Incomplete county page")
        for feature in batch:
            a = feature.get("attributes",{})
            key = (clean(a.get("unquieid")), a.get("ESRI_OID"))
            missing = set(SELECT)-set(a)
            for field in missing:
                missing_fields[field] += 1
            if not key[0]:
                problems["blank_unquieid"] += 1
            if type(key[1]) is not int:
                problems["noninteger_oid_"+type(key[1]).__name__] += 1
            if not missing and key[0] and type(key[1]) is int:
                selected = {k:a[k] for k in SELECT}
                if key in seen:
                    # Ties can destabilize offset pagination. Only accept identical
                    # repetitions when the entire result fits in one complete page.
                    if expected > 250:
                        problems["duplicate_across_paginated_snapshot"] += 1
                    elif seen[key] != selected:
                        problems["conflicting_composite"] += 1
                seen[key] = selected
                rows.append(selected)
    if count()!=expected:
        raise ValueError("County snapshot count changed")
    if problems or missing_fields:
        raise ValueError("County row-key diagnostics: "+json.dumps(dict(expected=expected,problems=dict(problems),missing_fields=dict(missing_fields)),sort_keys=True))
    return rows


def research(raw,today):
    groups = defaultdict(list)
    for a in raw:
        permit = clean(a.get("PermitNumber"))
        if permit:
            groups[permit].append(a)
    candidates, conflicts = [],0
    for permit, rows in sorted(groups.items()):
        # Permit identity can repeat across parcels. Only identical substantive
        # rows collapse; hold conflicting addresses/scope/issue dates.
        variants = {tuple(clean(r.get(k)) for k in SELECT if k not in ("unquieid","ESRI_OID")) for r in rows}
        if len(variants)!=1:
            conflicts+=1
            continue
        row=rows[0]
        desc,typ=clean(row["Comments"]),clean(row["Type"])
        if not COMMERCIAL.search(desc+" "+typ) or RESIDENTIAL.search(desc+" "+typ):
            continue
        epoch=row["attIssueDate"]
        if not isinstance(epoch,(int,float)) or isinstance(epoch,bool):
            continue
        instant=dt.datetime.fromtimestamp(epoch/1000,dt.timezone.utc)
        local=instant.astimezone(ZoneInfo("America/Edmonton")).date()
        utc=instant.date()
        if not any(0<= (today-d).days<=89 for d in (local,utc)):
            continue
        # Date-only source semantics are not independently verified; preserve both
        # days and withhold from production freshness feeds.
        candidates.append(dict(source="county_grande_prairie_development",city=clean(row["MUNICIPALITY"]),
            province="AB",record_id=permit,description=desc,category=typ,address=clean(row["FULLADDRESS"]),
            issue_timestamp_utc=instant.isoformat(),issue_day_utc=utc.isoformat(),
            issue_day_alberta=local.isoformat(),source_date="",date_basis="ISSUE_DAY_REVIEW_REQUIRED",
            both_days_recent=all(0<=(today-d).days<=4 for d in (local,utc)),
            source_url=LAYER,licence_url=LICENCE,attribution=ATTRIBUTION,date_reference_doc=DATE_DOC,
            procurement_state="UNVERIFIED",publication=False))
    return candidates,conflicts


def run(output,today):
    output.mkdir(parents=True,exist_ok=True)
    try:
        raw=fetch(today)
        rows,conflicts=research(raw,today)
        save_json(output/"COUNTY_GP_RESEARCH_ONLY.json",rows)
        report=dict(status="OK",raw_recent_rows=len(raw),
            identical_duplicate_rows=len(raw)-len({(clean(r["unquieid"]),r["ESRI_OID"]) for r in raw}),
            commercial_candidates=len(rows),
            conflicting_permit_groups=conflicts,both_days_recent_candidates=sum(r["both_days_recent"] for r in rows),
            dated_five_day_candidates=0,verified_buyer_ready=0,publication=False)
    except Exception as e:
        report=dict(status="FAILED",error=str(e),prior_output_not_current=True,publication=False)
    save_json(output/"COUNTY_GP_STATUS.json",report)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    r=run(p.parse_args().output,dt.datetime.now(ZoneInfo("America/Edmonton")).date())
    print(json.dumps(r,indent=2))
    raise SystemExit(0 if r["status"]=="OK" else 1)
