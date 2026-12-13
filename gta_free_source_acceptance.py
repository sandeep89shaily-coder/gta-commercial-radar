"""Explicit live acceptance pilot; no paid services, bulk grants download or publication."""
from __future__ import annotations
import argparse,datetime as dt,json,os,subprocess,sys
from pathlib import Path
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
ROOT=Path(__file__).resolve().parent
def run(results,*,news=None,diagnostic=None,sec=None):
    root=Path(results).resolve()
    if root.is_relative_to(ROOT):raise ValueError("Use a private directory outside repository")
    root.mkdir(parents=True,exist_ok=True)
    status={"publication":False,"paid_services":False,"production_activated":False,"bulk_grants_downloaded":False,"sources":{}}
    def lane(name,operation):
        try:status["sources"][name]=operation()
        except Exception as exc:status["sources"][name]={"status":"HELD","error_type":type(exc).__name__}
    def run_news():
        from gta_federal_commercial_news import run
        return (news or run)(root/"federal_news")
    def run_diagnostic():
        from gta_official_source_diagnostic import run
        return (diagnostic or run)(root/"official_endpoint_status.json")
    lane("federal_news",run_news)
    lane("official_endpoints",run_diagnostic)
    agent=os.environ.get("SEC_USER_AGENT","").strip()
    if "@" in agent and "YOUR_REAL_CONTACT_EMAIL" not in agent:
        def run_sec():
            from gta_corporate_intelligence_collector import run
            target=root/"sec_pilot"
            code=(sec or run)(target,agent,["IAG","FFMGF","MINE","ELBM","DNN","MUX"],30)
            report=json.loads((target/"GTA_RADAR_CORPORATE_STATUS.json").read_text(encoding="utf-8"))
            return {"return_code":code,"collector_status":report.get("status"),"resolved_issuers":report.get("resolved_issuers"),"new_candidate_signals":report.get("new_candidate_signals",0),"full_daily_watchlist_tested":False}
        lane("sec_six_issuer_pilot",run_sec)
    else:status["sources"]["sec_six_issuer_pilot"]={"status":"HELD_MISSING_MONITORED_CONTACT"}
    status["status"]="PILOT_ATTEMPTED_REVIEW_INDIVIDUAL_RESULTS"
    status["recorded_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
    out=root/"FREE_SOURCE_ACCEPTANCE_STATUS.json"
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(status,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(out)
    return status
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.results),indent=2))
