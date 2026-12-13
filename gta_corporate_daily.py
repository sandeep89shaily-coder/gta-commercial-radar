"""Optional daily SEC corporate review lane. No paid calls or publication."""
from __future__ import annotations
import csv, datetime as dt, json, os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from gta_corporate_intelligence_collector import run as collect, save_json
from gta_corporate_lifecycle_review import run as match
ROOT=Path(__file__).resolve().parent
BATCH_SIZE=50
LOOKBACK=30
def run_daily(results, *, day=None):
    root=Path(results).resolve()/"CORPORATE_INTELLIGENCE_REVIEW"
    if root.is_relative_to((ROOT/"website").resolve()):
        raise ValueError("Review outputs cannot be written inside website")
    base={"publication":False,"outreach_authorized":False,"paid_services":False}
    agent=os.environ.get("SEC_USER_AGENT","").strip()
    if os.environ.get("COMINTEL_CORPORATE_ENABLE")!="1":
        return dict(base,status="DISABLED_PENDING_LIVE_VALIDATION")
    if "@" not in agent or "YOUR_REAL_CONTACT_EMAIL" in agent:
        return dict(base,status="HELD_MISSING_SEC_CONTACT")
    if day is None:
        try: day=dt.datetime.now(ZoneInfo("America/Toronto")).date()
        except ZoneInfoNotFoundError:
            # Windows installations may lack IANA tzdata. Fail closed, not a UTC rotation.
            return dict(base,status="HELD_MISSING_TORONTO_TZDATA")
    with (ROOT/"corporate_intelligence_watchlist.csv").open(encoding="utf-8-sig",newline="") as f:
        tickers=list(dict.fromkeys(row["ticker"].strip().upper() for row in csv.DictReader(f)))
    if not tickers: raise ValueError("Empty corporate watchlist")
    root.mkdir(parents=True,exist_ok=True)
    daily=root/"GTA_RADAR_CORPORATE_DAILY_STATUS.json"
    previous=json.loads(daily.read_text(encoding="utf-8")) if daily.exists() else {}
    # Do not rotate within a day; prevent repeated network requests on multiple daily runs.
    if previous.get("day")==str(day):
        return dict(previous,collection_performed_this_run=False,reused_same_day_status=True)
    count=(len(tickers)+BATCH_SIZE-1)//BATCH_SIZE
    index=day.toordinal()%count
    batch=tickers[index*BATCH_SIZE:(index+1)*BATCH_SIZE]
    # Write a run marker before collection so a failed/blocked run cannot hammer SEC.
    summary=dict(base,day=str(day),batch_index=index,batch_count=count,requested_tickers=len(batch),watchlist_size=len(tickers),lookback_days=LOOKBACK,status="STARTED",collection_performed_this_run=False)
    save_json(daily,summary)
    try:
        rc=collect(root,agent,batch,LOOKBACK)
        status=json.loads((root/"GTA_RADAR_CORPORATE_STATUS.json").read_text(encoding="utf-8"))
        summary.update(collection_performed_this_run=True,collector_status=status.get("status"),collector_return_code=rc,new_candidate_signals=status.get("new_candidate_signals",0))
        # On failed source access do not misrepresent older evidence as current.
        if status.get("status") not in {"PASSED","PARTIAL"}:
            summary["status"]="COLLECTION_HELD"
        else:
            summary["lifecycle_review"]=match(root)
            summary["status"]="REVIEW_READY" if rc==0 else "PARTIAL_REVIEW_READY"
    except Exception as exc:
        summary.update(status="CORPORATE_REVIEW_HELD",error_type=type(exc).__name__)
    save_json(daily,summary)
    return summary
