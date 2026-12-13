"""Stream a locally downloaded official grants CSV into a review-only Ontario queue."""
from __future__ import annotations
import argparse,csv,datetime as dt,hashlib,json,re
from pathlib import Path
from decimal import Decimal,InvalidOperation
SOURCE="https://open.canada.ca/data/dataset/432527ab-7aac-45b5-81d6-7597107a7013/resource/1d15a62f-5656-49ad-8c88-f40ce689d831"
ATTRIBUTION="Contains information licensed under the Open Government Licence – Canada."
REQUIRED=set("ref_number amendment_number amendment_date recipient_type recipient_province recipient_legal_name recipient_city agreement_title_en description_en agreement_start_date agreement_value owner_org".split())
ASSET=re.compile(r"\b(?:manufactur\w*|factory|plant|mill|smelter|mine|mining|warehouse|industrial|processing|data cent\w+|equipment|production line|power generation|substation|infrastructure|robot\w*)\b",re.I)
ACTION=re.compile(r"\b(?:expan\w*|construct\w*|moderniz\w*|upgrad\w*|install\w*|automat\w*|acquir\w*|purchase|build\w*|capital|capacity|feasibility|commercial.scale|retrofit\w*)\b",re.I)
def parse_date(value):
    try:return dt.date.fromisoformat(value)
    except (ValueError,TypeError):return None
def candidate(r,cutoff,today):
    if r.get("recipient_type","").strip()!="F" or r.get("recipient_province","").strip()!="ON":return None
    if not r.get("ref_number") or not r.get("owner_org") or not r.get("recipient_legal_name"):return None
    amend=r.get("amendment_number","").strip()
    if not amend.isdigit():return None
    event=parse_date(r.get("amendment_date") if int(amend)>0 else r.get("agreement_start_date"))
    if event is None or not cutoff<=event<=today:return None
    title=r.get("agreement_title_en","")
    desc=r.get("description_en","")
    if not (ASSET.search(title+" "+desc) and ACTION.search(title+" "+desc)):return None
    try:
        value=Decimal(r["agreement_value"])
        if not value.is_finite():raise InvalidOperation
    except (InvalidOperation,ValueError,TypeError):return None
    ident=hashlib.sha256((r["owner_org"]+"|"+r["ref_number"]+"|"+amend).encode()).hexdigest()[:24]
    return {"signal_id":ident,"source":"CANADA_FEDERAL_GRANTS","source_url":SOURCE,"reference_number":r["ref_number"],"department":r["owner_org"],"amendment_number":amend,"agreement_event_date":str(event),"agreement_start_date":r.get("agreement_start_date"),"agreement_end_date":r.get("agreement_end_date"),"agreement_value_cad":str(value),"company":r["recipient_legal_name"],"recipient_city":r.get("recipient_city"),"title":title,"description":desc,"program":r.get("prog_name_en"),"additional_information":r.get("additional_information_en"),"classification":"FUNDING_SIGNAL_REVIEW_ONLY","project_location_verified":False,"buyer_verified":False,"open_supplier_package_verified":False,"publication":False,"attribution":ATTRIBUTION}
def run(source,results,*,days=365,today=None):
    today=today or dt.date.today()
    if not 1<=days<=3650:raise ValueError("Invalid date window")
    root=Path(results).resolve()
    if root.is_relative_to(Path(__file__).resolve().parent/"website"):raise ValueError("Review outputs must remain outside website")
    cutoff=today-dt.timedelta(days=days-1)
    records={};seen=0;conflicts=set()
    with Path(source).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not REQUIRED.issubset(reader.fieldnames or []):raise ValueError("Missing required official schema columns")
        for r in reader:
            seen+=1
            item=candidate(r,cutoff,today)
            if item is None:continue
            key=item["signal_id"]
            if key in records and records[key]!=item:conflicts.add(key)
            else:records[key]=item
    root.mkdir(parents=True,exist_ok=True)
    rows=[r for k,r in records.items() if k not in conflicts]
    rows.sort(key=lambda r:(r["agreement_event_date"],r["signal_id"]),reverse=True)
    payload={"status":"REVIEW_READY" if not conflicts else "PARTIAL_CONFLICTS_HELD","source_url":SOURCE,"attribution":ATTRIBUTION,"rows_scanned":seen,"candidates":len(rows),"conflicting_record_ids":sorted(conflicts),"window_start":str(cutoff),"window_end":str(today),"publication":False,"source_freshness_verified":False,"network_access":False,"records":rows}
    out=root/"GTA_RADAR_FEDERAL_GRANT_REVIEW.json"
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(out)
    return {k:v for k,v in payload.items() if k!="records"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--days",type=int,default=365)
    a=p.parse_args()
    print(json.dumps(run(a.csv,a.results,days=a.days),indent=2))
