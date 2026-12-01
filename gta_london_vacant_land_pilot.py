"""London open-data vacant land inventory. No dated lead or procurement claims."""
import argparse
import json
import re
from pathlib import Path
from gta_alberta_municipal_pilot import check_robots, read_response, clean, save_json

HOST = "https://maps.london.ca"
LAYER = HOST + "/server/rest/services/OpenData/OpenData_Community/MapServer/20"
LICENCE = "https://london.ca/government/council-civic-administration/open-data"
FIELDS = ("OBJECTID", "Category", "PlanningDistrict", "GeneralLandUse", "Status",
          "SubdivisionFileNumber", "SitePlanFileNumber", "Hectares", "ICI_VLI", "LastEditDate")
LAND = re.compile(r"\b(industrial|commercial|institutional|employment)\b",re.I)
NONRES = re.compile(r"\b(residential|mixed.use)\b",re.I)


def fetch(download=read_response,robots=check_robots):
    robots(HOST,(LAYER,LAYER+"/query"))
    meta=json.loads(download(LAYER,params={"f":"json"}))
    fields={f.get("name") for f in meta.get("fields",[])}
    if meta.get("id")!=20 or meta.get("name")!="Vacant Land Inventory" or not set(FIELDS).issubset(fields):
        raise ValueError("London VLI identity/schema mismatch")
    if not meta.get("advancedQueryCapabilities",{}).get("supportsPagination"):
        raise ValueError("London VLI pagination unconfirmed")
    where="1=1"
    def count():
        n=json.loads(download(LAYER+"/query",params=dict(f="json",where=where,
            returnCountOnly="true",returnGeometry="false"))).get("count")
        if type(n) is not int or not 0<=n<=20000:
            raise ValueError("London VLI invalid or excessive count")
        return n
    expected=count()
    rows,seen=[],set()
    for offset in range(0,expected,250):
        params=dict(f="json",where=where,outFields=",".join(FIELDS),returnGeometry="false",
                    orderByFields="OBJECTID ASC",resultOffset=offset,resultRecordCount=250)
        result=json.loads(download(LAYER+"/query",params=params))
        batch=result.get("features")
        if not isinstance(batch,list) or len(batch)!=min(250,expected-offset):
            raise ValueError("Incomplete London VLI page")
        for feature in batch:
            row=feature.get("attributes",{})
            oid=row.get("OBJECTID")
            if not set(FIELDS).issubset(row) or type(oid) is not int or oid in seen:
                raise ValueError("London VLI schema or row identity failure")
            seen.add(oid)
            rows.append({k:row[k] for k in FIELDS})
    if count()!=expected:
        raise ValueError("London VLI count changed during fetch")
    return rows


def research(raw):
    results=[]
    for row in raw:
        use=clean(row["GeneralLandUse"])
        status=clean(row["Status"])
        if not LAND.search(use) or NONRES.search(use) or not status.casefold().startswith("vacant"):
            continue
        site=clean(row["SitePlanFileNumber"])
        sub=clean(row["SubdivisionFileNumber"])
        results.append(dict(city="London",province="ON",inventory_feature_id=row["OBJECTID"],
            source="london_vacant_land_inventory",land_use=use,inventory_status=status,
            planning_district=clean(row["PlanningDistrict"]),category=clean(row["Category"]),
            hectares=row["Hectares"],ici_flag_raw=clean(row["ICI_VLI"]),
            site_plan_file_reference=site,subdivision_file_reference=sub,
            publisher_last_edit_raw=row["LastEditDate"],source_publication_date="",
            construction_pending_signal=status.casefold()=="vacant construction pending",
            source_url=LAYER,licence_url=LICENCE,attribution="City of London Open Data",
            evidence_state="LAND_INVENTORY_ONLY_INDEPENDENT_PROJECT_CONFIRMATION_REQUIRED",
            procurement_state="UNVERIFIED",publication=False))
    return results


def prioritize(records):
    # Keep only features with an explicit planning-file or construction signal.
    # Do not conflate separate parcels or count file references as unique projects.
    selected=[r for r in records if r["construction_pending_signal"]
              or r["site_plan_file_reference"] or r["subdivision_file_reference"]]
    return sorted(selected,key=lambda r:(
        not r["construction_pending_signal"],
        not bool(r["site_plan_file_reference"]),
        not bool(r["subdivision_file_reference"]),
        r["planning_district"],r["inventory_feature_id"]))

def run(output):
    output.mkdir(parents=True,exist_ok=True)
    try:
        raw=fetch()
        records=research(raw)
        save_json(output/"LONDON_VLI_RESEARCH_ONLY.json",records)
        priority=prioritize(records)
        save_json(output/"LONDON_VLI_PRIORITY_REVIEW.json",priority)
        report=dict(status="OK",source_rows=len(raw),ici_vacant_features=len(records),
            priority_review_features=len(priority),
            construction_pending_features=sum(r["construction_pending_signal"] for r in records),
            features_with_site_plan_reference=sum(bool(r["site_plan_file_reference"]) for r in records),
            features_with_subdivision_reference=sum(bool(r["subdivision_file_reference"]) for r in records),
            distinct_site_plan_references=len({r["site_plan_file_reference"] for r in records if r["site_plan_file_reference"]}),
            dated_five_day_candidates=0,verified_buyer_ready=0,publication=False)
    except Exception as e:
        report=dict(status="FAILED",error=str(e),prior_output_not_current=True,publication=False)
    save_json(output/"LONDON_VLI_STATUS.json",report)
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    result=run(parser.parse_args().output)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["status"]=="OK" else 1)
