"""Review normalized corporate lobbying records only; no personal information output.

The source archives have relational tables. A reviewed dictionary-based join must
produce the normalized input before this tool can process real records.
"""
from __future__ import annotations
import argparse,csv,datetime as dt,json,re,unicodedata
from pathlib import Path
SOURCE="https://lobbycanada.gc.ca/en/open-data/"
ATTRIBUTION="Contains information licensed under the Open Data Licence Agreement — Office of the Commissioner of Lobbying."
FIELDS={"registration_id","organization_name","event_date","event_type","subject_text"}
TOPICS={
 "CAPITAL_INVESTMENT":r"\b(?:capital investment|capital expenditure|industrial expansion|manufacturing capacity|plant expansion)\b",
 "PUBLIC_FUNDING":r"\b(?:government funding|financial assistance|investment incentive|government contribution|grant funding)\b",
 "ENERGY_INFRASTRUCTURE":r"\b(?:transmission line|power generation|nuclear facility|energy infrastructure|electricity infrastructure)\b",
 "MINING_DEVELOPMENT":r"\b(?:mine development|mining project|critical mineral|mineral processing|mining infrastructure)\b",
 "PROJECT_APPROVALS":r"\b(?:environmental assessment|project approval|construction permit|regulatory approval)\b",
}
def norm(value):
    return " ".join(unicodedata.normalize("NFKC",value or "").casefold().split())
def run(source,watchlist,results,*,days=90,today=None):
    today=today or dt.date.today()
    if not 1<=days<=3650: raise ValueError("Invalid lookback")
    cutoff=today-dt.timedelta(days=days-1)
    root=Path(results).resolve()
    if root.is_relative_to(Path(__file__).resolve().parent/"website"):raise ValueError("Private review outputs only")
    # Only names from an analyst-maintained corporate register are retained.
    with Path(watchlist).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if "organization_candidate" not in (reader.fieldnames or []):raise ValueError("Missing corporate organization register")
        orgs={norm(r["organization_candidate"]):r["organization_candidate"] for r in reader if r.get("organization_candidate")}
    records={};conflicts=set();seen=0
    with Path(source).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not FIELDS.issubset(reader.fieldnames or []):raise ValueError("Expected normalized registration/communication fields; raw archive unsupported")
        for r in reader:
            seen+=1
            org=orgs.get(norm(r["organization_name"]))
            if not org:continue
            event=r["event_type"].strip().upper()
            if event not in {"REGISTRATION","COMMUNICATION"}:continue
            try:day=dt.date.fromisoformat(r["event_date"])
            except (ValueError,TypeError):continue
            if not cutoff<=day<=today:continue
            rid=r["registration_id"].strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",rid):continue
            topics=sorted(name for name,pattern in TOPICS.items() if re.search(pattern,r["subject_text"],re.I))
            if not topics:continue
            key=(rid,org,day.isoformat(),event)
            # Retain only controlled topic labels, not free text, contact names,
            # officials, emails, telephone numbers, or addresses.
            if key in records:records[key]["topics"]=sorted(set(records[key]["topics"])|set(topics))
            else:records[key]={"registration_id":rid,"company":org,"event_date":day.isoformat(),"event_type":event,"topics":topics,"source_url":SOURCE,"classification":"LOBBYING_ACTIVITY_REVIEW_ONLY","ontario_project_verified":False,"investment_verified":False,"open_supplier_package_verified":False,"publication":False}
    rows=sorted(records.values(),key=lambda r:(r["event_date"],r["registration_id"]),reverse=True)
    payload={"status":"NORMALIZED_REVIEW_READY","rows_scanned":seen,"candidate_count":len(rows),"source":SOURCE,"attribution":ATTRIBUTION,"raw_archive_schema_validated":False,"publication":False,"records":rows}
    root.mkdir(parents=True,exist_ok=True)
    out=root/"GTA_RADAR_LOBBYING_REVIEW.json"
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(out)
    return {k:v for k,v in payload.items() if k!="records"}
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--normalized-csv",type=Path,required=True)
    parser.add_argument("--watchlist",type=Path,required=True)
    parser.add_argument("--results",type=Path,required=True)
    parser.add_argument("--days",type=int,default=90)
    a=parser.parse_args()
    print(json.dumps(run(a.normalized_csv,a.watchlist,a.results,days=a.days),indent=2))
