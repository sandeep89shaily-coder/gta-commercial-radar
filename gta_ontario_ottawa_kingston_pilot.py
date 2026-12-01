"""Ontario municipal GIS planning and permit research intake; never publication."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from gta_alberta_municipal_pilot import check_robots, read_response, clean, save_json, COMMERCIAL, RESIDENTIAL, CLOSED

SOURCES = {
    "Kingston permits": dict(city="Kingston",url="https://api.cityofkingston.ca/gis_unfed/rest/services/Planning/BuildingPermits_FGDB/MapServer/0",
        ident="PERMIT_NUMBER",address="ADDRESS",category="USE_TYPE",status="STATUS",desc="PROJECTDESCRIPTION",
        dates=("DATE_APPLICATION","DATE_ISSUE"),extra=("TYPE_OF_WORK","TOTALVALUATION"),
        licence="https://www.cityofkingston.ca/media/wtpgpkb0/gis_license_opendata.pdf",
        rights_state="OPEN_DATA_CATALOGUE_LICENSED_PERMIT_REVIEW_ONLY",identity_state="BUILDING_PERMIT_NUMBER"),
    "Welland": dict(url="https://arcgisweb.welland.ca/serverprodpub/rest/services/OpenData/OPENDATA_Plan_SitePlans_Parcels/FeatureServer/0",
        ident="OBJECTID",address="CivicAddr",category="MajorUse",status="Status",desc="IntendUse",
        dates=("DateRecd",),extra=("ConstType",),
        licence="https://niagaraopendata.ca/dataset/city-of-welland-site-plan-applications",
        rights_state="OPEN_DATA_CATALOGUE_LICENSED_PARCEL_REVIEW_ONLY"),
    "Belleville": dict(url="https://gis.belleville.ca/arcgis/rest/services/BV_GIS/Development_Applications/MapServer/0",
        ident="Application_Number", address="Location", category="Application_Type",
        status="Application_Status", desc="Proposal",
        dates=("Date_Received","Deemed_Complete_Date","Public_Meeting_Date","Council_Date","Notice_of_Decision"),
        extra=("File_Number","Common_File_Number","Project_Number","Gross_Floor_Area_SQ__M_"),
        licence="", rights_state="DATASET_SPECIFIC_REUSE_UNVERIFIED"),
    "Ottawa": dict(url="https://maps.ottawa.ca/arcgis/rest/services/Development_Applications/MapServer/0",
        ident="APPLICATION_NUMBER", address="ADDRESS_NUMBER_ROAD_NAME", category="APPLICATION_TYPE_EN",
        status="OBJECT_CURRENT_STATUS_EN", dates=("APPLICATION_DATE","OBJECT_CURRENT_STATUS_DATE"),
        licence="https://ottawa.ca/en/city-hall/open-transparent-and-accountable-government/open-data/open-data-licence-version-20"),
    "Kingston": dict(url="https://api.cityofkingston.ca/gis_unfed/rest/services/Planning/PlanningApplications_FGDB/MapServer/0",
        ident="RECORD_ID", address="ADDR_FULL", category="RECORD_TYPE", status="RECORD_STATUS",
        desc="DESCRIPTION", dates=("PUBLIC_MEETING_DATE",),
        licence="https://www.cityofkingston.ca/media/wtpgpkb0/gis_license_opendata.pdf"),
}

def fetch(city, *, authorized=False, download=read_response, robots=check_robots):
    if not authorized:
        raise ValueError("Dataset-specific access and reuse confirmation required")
    s=SOURCES[city]
    url=s["url"]
    robots("https://"+urlsplit(url).netloc,(url,url+"/query"))
    meta=json.loads(download(url,params={"f":"json"}))
    oid=meta.get("objectIdField") or meta.get("objectIdFieldName")
    fields={f["name"]:f["type"] for f in meta.get("fields",[])}
    if not oid:
        ids=[k for k,v in fields.items() if v=="esriFieldTypeOID"]
        oid=ids[0] if len(ids)==1 else None
    required={s[k] for k in ("ident","address","category","status")} | set(s["dates"])
    required.update(s.get("extra", ()))
    if s.get("desc"):
        required.add(s["desc"])
    if not oid or fields.get(oid)!="esriFieldTypeOID" or not required.issubset(fields):
        raise ValueError("Unexpected schema or missing object ID")
    if not meta.get("advancedQueryCapabilities",{}).get("supportsPagination"):
        raise ValueError("Pagination not confirmed")
    def query(**params):
        return json.loads(download(url+"/query",params=dict(f="json",where="1=1",returnGeometry="false",**params)))
    def count():
        n=query(returnCountOnly="true").get("count")
        if type(n) is not int or not 0<=n<=30000:
            raise ValueError("Invalid or excessive record count")
        return n
    n=count()
    limit=min(250,int(meta.get("maxRecordCount",0)))
    if limit<1:
        raise ValueError("Invalid page size")
    seen=set()
    rows=[]
    required.add(oid)
    for offset in range(0,n,limit):
        batch=query(outFields=",".join(sorted(required)),orderByFields=oid+" ASC",
                    resultOffset=offset,resultRecordCount=limit).get("features")
        if not isinstance(batch,list) or len(batch)!=min(limit,n-offset):
            raise ValueError("Incomplete page")
        for feature in batch:
            row=feature["attributes"]
            if not required.issubset(row) or type(row[oid]) is not int or row[oid] in seen:
                raise ValueError("Record schema or identity conflict")
            seen.add(row[oid])
            rows.append({k:row[k] for k in required})
    if count()!=n:
        raise ValueError("Source changed during collection")
    return rows

def research(city, rows):
    s=SOURCES[city]
    groups=defaultdict(list)
    for row in rows:
        ident=clean(row.get(s["ident"]))
        if ident:
            groups[ident].append(row)
    candidates=[]
    conflicts=0
    output_city=s.get("city",city)
    for ident, group in sorted(groups.items()):
        keys=[s[k] for k in (("category","status") if city=="Ottawa" else ("address","category","status"))]+list(s["dates"])
        keys.extend(s.get("extra", ()))
        if s.get("desc"):
            keys.append(s["desc"])
        if len({tuple(clean(r.get(k)) for k in keys) for r in group})!=1:
            conflicts+=1
            continue
        row=group[0]
        description=clean(row.get(s.get("desc","")))
        category=clean(row.get(s["category"]))
        status=clean(row.get(s["status"]))
        addresses=sorted({clean(r.get(s["address"])) for r in group if clean(r.get(s["address"]))})
        address="; ".join(addresses) if city=="Ottawa" else clean(row.get(s["address"]))
        scope=description+" "+category
        if not address or RESIDENTIAL.search(scope) or CLOSED.search(status):
            continue
        commercial = bool(COMMERCIAL.search(scope))
        # Ottawa map metadata does not expose a description. Generic application
        # types must remain in a scope-verification queue, not disappear or
        # be labelled commercial without supporting evidence.
        scope_unknown = city == "Ottawa" and not description and not commercial
        if not commercial and not scope_unknown:
            continue
        candidates.append(dict(city=output_city,province="ON",record_id=ident,address=address,
            source_lane=city,
            description=description,category=category,source_status=status,
            parcel_addresses=addresses,
            raw_source_dates={k:row.get(k) for k in s["dates"]},source_publication_date="",
            source_url=s["url"],licence_url=s["licence"],
            source_reference_fields={k:row.get(k) for k in s.get("extra", ())},
            rights_state=s.get("rights_state","OPERATOR_CONFIRMATION_REQUIRED"),
            attribution=("Contains information licensed under the Open Government Licence – City of Ottawa." if city=="Ottawa" else "Contains information licensed under the Open Data Licence – City of Kingston." if output_city=="Kingston" else "Contains information licensed under the Open Government Licence – City of Welland." if city=="Welland" else ""),
            commercial_candidate=commercial, scope_verification_required=scope_unknown,
            identity_state=s.get("identity_state","PARCEL_ROW_ID_NOT_APPLICATION_ID" if city=="Welland" else "APPLICATION_ID"),
            procurement_state="UNVERIFIED",publication=False))
    return candidates,conflicts

def run(output, authorized=()):
    output.mkdir(parents=True,exist_ok=True)
    reports={}
    for city in SOURCES:
        try:
            raw=fetch(city,authorized=city in authorized)
            rows,conflicts=research(city,raw)
            save_json(output/(city.upper()+"_PLANNING_RESEARCH_ONLY.json"),rows)
            reports[city]=dict(status="OK",source_rows=len(raw),commercial_candidates=sum(r["commercial_candidate"] for r in rows),
                scope_verification_queue=sum(r["scope_verification_required"] for r in rows),
                conflicting_id_groups=conflicts,dated_five_day_candidates=0,verified_buyer_ready=0,publication=False)
        except Exception as e:
            reports[city]=dict(status="FAILED_OR_HELD",error=str(e),prior_output_not_current=True,publication=False)
    save_json(output/"OTTAWA_KINGSTON_STATUS.json",reports)
    return reports

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--authorized-city",action="append",choices=list(SOURCES),default=[],
                   help="Operator confirms precise dataset rights and automated access; retain evidence separately")
    a=p.parse_args()
    result=run(a.output,a.authorized_city)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if all(r["status"]=="OK" for r in result.values()) else 1)
