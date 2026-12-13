"""Compare verified schema-mapped official project snapshots. No network or publication."""
from __future__ import annotations
import argparse,csv,datetime as dt,hashlib,json
from pathlib import Path
SOURCES={
    "HICC_PROJECTS":"https://open.canada.ca/data/en/dataset/beee0771-dab9-4be8-9b80-f8e8b3fdfd9d",
    "IAAC_ASSESSMENTS":"https://open.canada.ca/data/en/dataset/f4c51eaa-a6ca-48b9-a1fc-b0651da20509",
}
REQUIRED={"project_id","name","province"}
OPTIONAL={"status","recipient","municipality","federal_contribution","total_cost","forecast_start","forecast_end","decision_date","project_url"}
def run(source,csv_path,mapping_path,results,*,observed=None):
    if source not in SOURCES:raise ValueError("Unknown official dataset")
    day=dt.date.fromisoformat(observed) if observed else dt.date.today()
    mapping=json.loads(Path(mapping_path).read_text(encoding="utf-8"))
    if not REQUIRED<=mapping.keys() or not mapping.keys()<=REQUIRED|OPTIONAL or len(set(mapping.values()))!=len(mapping):
        raise ValueError("Explicit unique column mapping required")
    root=Path(results).resolve()
    if root.is_relative_to(Path(__file__).resolve().parent/"website"):raise ValueError("Review output only")
    root.mkdir(parents=True,exist_ok=True)
    ledger=root/f"GTA_RADAR_{source}_SNAPSHOT.json"
    prior=json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else {}
    digest=hashlib.sha256(json.dumps(mapping,sort_keys=True).encode()).hexdigest()
    if prior and prior["mapping_digest"]!=digest:raise ValueError("Schema mapping changed: use a separate review baseline")
    if prior and str(day)<prior["observed"]:raise ValueError("Snapshot observation precedes baseline")
    records={};scanned=0;conflicts=set()
    with Path(csv_path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not set(mapping.values())<=set(reader.fieldnames or []):raise ValueError("Snapshot columns do not match reviewed mapping")
        for raw in reader:
            scanned+=1
            row={k:(raw.get(v) or "").strip() for k,v in mapping.items()}
            if row["province"].casefold() not in {"on","ontario"}:continue
            key=row["project_id"]
            if not key or not row["name"]:raise ValueError("Ontario record lacks project ID or name")
            if key in records and records[key]!=row:conflicts.add(key)
            records[key]=row
    if conflicts:raise ValueError("Conflicting duplicate official project IDs; baseline unchanged")
    if not records:raise ValueError("No Ontario project rows; baseline unchanged")
    old=prior.get("records",{})
    changes=[]
    for key,row in records.items():
        before=old.get(key)
        delta={k:{"previous":before.get(k),"current":v} for k,v in row.items() if before is not None and before.get(k)!=v}
        if before is None or delta:
            changes.append({"official_project_id":key,"observation":"FIRST_SNAPSHOT_OBSERVATION" if before is None else "SOURCE_FIELDS_CHANGED","fields_changed":delta,"project":row,"source_url":SOURCES[source],"project_event_date_verified":False,"open_supplier_package_verified":False,"publication":False})
    # Missing records never become cancelled or deleted automatically.
    missing=sorted(set(old)-set(records))
    payload={"source":source,"source_url":SOURCES[source],"observed":str(day),"mapping_digest":digest,"rows_scanned":scanned,"ontario_records":len(records),"changes":changes,"missing_ids_review_only":missing,"publication":False,"source_freshness_verified":False}
    def save(path,obj):
        temp=path.with_suffix(".tmp");temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8");temp.replace(path)
    save(root/f"GTA_RADAR_{source}_CHANGES.json",payload)
    save(ledger,{"observed":str(day),"mapping_digest":digest,"records":dict(old,**records)})
    return {k:v for k,v in payload.items() if k!="changes"}|{"changes_count":len(changes)}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",choices=SOURCES,required=True)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--mapping",type=Path,required=True)
    p.add_argument("--results",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.source,a.csv,a.mapping,a.results),indent=2))
