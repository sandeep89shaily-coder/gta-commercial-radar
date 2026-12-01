"""Authorized municipal CSV research intake. No network or publication.
All municipalities except Thunder Bay use an explicit operator-verified column mapping; Thunder Bay uses
the previously identified permit schema. Neither is a live collector.
"""
import argparse
import csv
import json
import re
from pathlib import Path
from gta_alberta_municipal_pilot import COMMERCIAL, RESIDENTIAL, CLOSED, clean

THUNDER={"id":"PERMIT_NUMBER","address":"PROPERTYLOCATION","description":"FOLDERDESCRIPTION",
"category":"WORKDESC","status":"STATUSDESC","value":"CONSTRUCTION_VALUE",
"application_date":"INDATE","issue_date":"ISSUEDATE","completion_date":"FINALDATE"}
REQUIRED={"id","address","description","category","status"}
OPTIONAL={"value","application_date","issue_date","completion_date"}
OXFORD_CITIES={"Woodstock","Ingersoll","Tillsonburg"}
SOURCE={
**{city:"https://www.oxfordcounty.ca/services-for-you/planning-and-development/development/applications/" for city in OXFORD_CITIES},
"Thunder Bay":"https://services5.arcgis.com/h9xShea49ZANgOtx/arcgis/rest/services/Building_Permits/FeatureServer",
"Bradford West Gwillimbury":"https://www.townofbwg.com/living-in-bwg/interactive-web-apps-and-static-maps/",
"Kingston":"https://www.cityofkingston.ca/building-and-renovating/building-permits/",
"Belleville":"https://gis.belleville.ca/arcgis/rest/services/BV_GIS/Development_Applications/MapServer/0",
"Quinte West":"https://quintewest.ca/planning-development-business/"}
def parse(city,path,mapping):
    required=REQUIRED | ({"municipality"} if city in OXFORD_CITIES else set())
    if city not in SOURCE or not required.issubset(mapping) or set(mapping)-required-OPTIONAL:
        raise ValueError("Invalid city or mapping")
    if any(not isinstance(v,str) or not v.strip() for v in mapping.values()) or len(set(mapping.values()))!=len(mapping):
        raise ValueError("Invalid or duplicate mapped columns")
    if path.stat().st_size>20_000_000:
        raise ValueError("Snapshot too large")
    rows={}
    conflicts=set()
    scanned=0
    matched=0
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f,strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or not set(mapping.values()).issubset(reader.fieldnames):
            raise ValueError("CSV schema mismatch")
        for row in reader:
            scanned+=1
            if scanned>50000 or None in row or any(row[k] is None for k in mapping.values()):
                raise ValueError("Invalid row or row limit")
            data={k:clean(row[v]) for k,v in mapping.items()}
            if city in OXFORD_CITIES and data.pop("municipality").casefold()!=city.casefold():
                continue
            matched+=1
            ident=data.pop("id")
            if not ident:
                continue
            if ident in rows and rows[ident]!=data:
                conflicts.add(ident)
            rows[ident]=data
    candidates=[]
    for ident,data in sorted(rows.items()):
        scope=data["description"]+" "+data["category"]
        if ident in conflicts or not data["address"] or not COMMERCIAL.search(scope) or RESIDENTIAL.search(scope) or CLOSED.search(data["status"]):
            continue
        candidates.append(dict(city=city,province="ON",record_id=ident,source_url=SOURCE[city],
            source_fields=data,source_publication_date="",date_basis="RAW_EXPORT_DATES_UNVERIFIED",
            procurement_state="UNVERIFIED",commercial_candidate=True,publication=False))
    return dict(records=candidates,source_rows=scanned,municipality_rows=matched,conflicting_ids=len(conflicts),live_collection=False,publication=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("city",choices=SOURCE)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--mapping",type=Path)
    p.add_argument("--authorized",action="store_true")
    a=p.parse_args()
    if not a.authorized:
        p.error("Authorized export required")
    if a.city!="Thunder Bay" and not a.mapping:
        p.error("Explicit verified export schema mapping required")
    mapping=json.loads(a.mapping.read_text(encoding="utf-8")) if a.mapping else THUNDER
    print(json.dumps(parse(a.city,a.snapshot,mapping),indent=2))
if __name__=="__main__":
    main()
