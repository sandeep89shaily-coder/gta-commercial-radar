"""Ottawa authorized open-data CSV intake, using an explicitly verified mapping.
No automatic download, no file-lead personal data, no publication.
"""
import argparse
import json
from pathlib import Path
from gta_alberta_municipal_pilot import COMMERCIAL, RESIDENTIAL, CLOSED, clean
import csv

SOURCE="https://open.ottawa.ca/datasets/ottawa::development-applications-1"
def parse(path,mapping):
    required={"id","description","category","status","street_number","street_name"}
    optional={"street_type","application_date","status_date"}
    if not required.issubset(mapping) or set(mapping)-required-optional:
        raise ValueError("Invalid mapping")
    if any(not isinstance(v,str) or not v.strip() for v in mapping.values()) or len(set(mapping.values()))!=len(mapping):
        raise ValueError("Invalid or duplicate mapped columns")
    if path.stat().st_size>20_000_000:
        raise ValueError("Export too large")
    rows={}
    conflicts=set()
    scanned=0
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f,strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or not set(mapping.values()).issubset(reader.fieldnames):
            raise ValueError("Schema mismatch")
        for row in reader:
            scanned+=1
            if scanned>50000 or None in row or any(row[k] is None for k in mapping.values()):
                raise ValueError("Malformed row or limit exceeded")
            r={k:clean(row[v]) for k,v in mapping.items()}
            ident=r.pop("id")
            if not ident:
                continue
            r["address"]=" ".join(v for v in (r.pop("street_number"),r.pop("street_name"),r.pop("street_type","")) if v)
            if ident in rows and rows[ident]!=r:
                conflicts.add(ident)
            rows[ident]=r
    records=[]
    for ident,r in sorted(rows.items()):
        scope=r["description"]+" "+r["category"]
        if ident in conflicts or not r["address"] or not COMMERCIAL.search(scope) or RESIDENTIAL.search(scope) or CLOSED.search(r["status"]):
            continue
        records.append(dict(city="Ottawa",province="ON",record_id=ident,source_url=SOURCE,
            source_fields=r,source_publication_date="",date_basis="RAW_EXPORT_DATES_UNVERIFIED",
            procurement_state="UNVERIFIED",publication=False))
    return dict(records=records,source_rows=scanned,conflicting_ids=len(conflicts),live_collection=False,publication=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("mapping",type=Path)
    p.add_argument("--authorized",action="store_true")
    a=p.parse_args()
    if not a.authorized:
        p.error("Authorized export required")
    print(json.dumps(parse(a.snapshot,json.loads(a.mapping.read_text(encoding="utf-8"))),indent=2))
if __name__=="__main__":
    main()
