"""Free federal news Atom review collector. No paid AI or publication."""
from __future__ import annotations
import argparse,datetime as dt,hashlib,json,re
from pathlib import Path
from urllib.parse import urlsplit
from gta_official_industrial_announcement_monitor import _http,_entries
ROOT=Path(__file__).resolve().parent
CONFIG=ROOT/"config/federal_commercial_news_feeds.json"
GEO=re.compile(r"\b(?:Ontario|Sudbury|Timmins|Thunder Bay|North Bay|Sault Ste\.? Marie|Kenora|Dryden|Red Lake|Toronto|Brampton|Mississauga|Hamilton|Windsor|Oshawa|Kingston|Ottawa|London|Sarnia|Kitchener|Waterloo|Guelph|Barrie|Brantford|Pickering|Darlington|Port Hope|Chalk River|Bruce County|Niagara)\b",re.I)
ASSET=re.compile(r"\b(?:manufactur\w*|plant|facilit\w*|mine|mining|mill|industrial|equipment|infrastructure|transmission|substation|nuclear|reactor|pipeline|railway|water treatment|wastewater|battery|processing|warehouse|port|data cent\w*)\b",re.I)
ACTION=re.compile(r"\b(?:invest\w*|fund\w*|expan\w*|construct\w*|approv\w*|licen[cs]\w*|moderniz\w*|upgrad\w*|commission\w*|procure\w*|contract|financ\w*|feasibility|capacity|refurbish\w*)\b",re.I)
HOSTS={"www.canada.ca","canada.ca","fednor.canada.ca","housing-infrastructure.canada.ca","infrastructure.gc.ca","www.infrastructure.gc.ca","www.cer-rec.gc.ca","cer-rec.gc.ca","www.cnsc-ccsn.gc.ca","cnsc-ccsn.gc.ca","www.nuclearsafety.gc.ca","nuclearsafety.gc.ca","cib-bic.ca","www.cib-bic.ca","ised-isde.canada.ca","natural-resources.canada.ca","www.nrcan.gc.ca","nrcan.gc.ca"}
def signal(e,source,today,days):
    link=urlsplit(e["url"])
    if link.scheme!="https" or link.hostname not in HOSTS or not link.path.strip("/"):return None
    try:day=dt.date.fromisoformat(e["publisher_date"])
    except (TypeError,ValueError):return None
    if not today-dt.timedelta(days=days-1)<=day<=today:return None
    text=e["title"]+" "+e["body"]
    geo=GEO.search(text)
    if not geo and source not in {"FEDNOR","FEDERAL_ONTARIO"}:return None
    if not (ASSET.search(text) and ACTION.search(text)):return None
    url=link._replace(fragment="",query="").geturl().rstrip("/")
    return {"signal_id":hashlib.sha256(url.encode()).hexdigest()[:24],"source_url":url,"title":e["title"],"publisher_reported_date":str(day),"location_mentioned":geo.group(0) if geo else "Ontario source filter only","source_ids":[source],"classification":"FEDERAL_NEWS_RESEARCH_ONLY","project_location_verified":False,"buyer_verified":False,"open_supplier_package_verified":False,"publication":False}
def save(path,payload):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)
def run(results,*,today=None,days=30,fetcher=None,config=CONFIG):
    today=today or dt.date.today()
    if not 1<=days<=365:raise ValueError("Invalid lookback")
    root=Path(results).resolve()
    if root.is_relative_to(ROOT/"website"):raise ValueError("Private review only")
    root.mkdir(parents=True,exist_ok=True)
    ledger=root/"GTA_RADAR_FEDERAL_NEWS_LEDGER.json"
    records=json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else {}
    health={};fresh={};sources=json.loads(Path(config).read_text(encoding="utf-8"))["feeds"]
    for f in sources:
        sid=f["id"]
        try:
            entries=_entries((fetcher or _http)(f["endpoint"]))
            if not entries:
                health[sid]={"status":"NO_DATED_ENTRIES","items":0};continue
            health[sid]={"status":"PARSED_DATED_ENTRIES","items":len(entries)}
            for entry in entries:
                row=signal(entry,sid,today,days)
                if row is None:continue
                k=row["signal_id"]
                previous=records.get(k)
                if previous:
                    row["source_ids"]=sorted(set(previous["source_ids"]+row["source_ids"]))
                    row["publisher_reported_date"]=min(previous["publisher_reported_date"],row["publisher_reported_date"])
                row["first_seen_by_radar"]=(previous or {}).get("first_seen_by_radar",str(today))
                row["last_seen_by_radar"]=str(today)
                records[k]=row;fresh[k]=row
        except Exception as exc:
            health[sid]={"status":"SOURCE_FAILED","error_type":type(exc).__name__}
    success=sum(v["status"]=="PARSED_DATED_ENTRIES" for v in health.values())
    if success:save(ledger,records)
    payload={"status":"ALL_FEEDS_PARSED" if success==len(sources) else "PARTIAL_FEEDS_PARSED" if success else "NO_FEEDS_PARSED","source_health":health,"sources_parsed":success,"candidates_this_run":len(fresh),"retained_candidates":len(records),"publication":False,"verified_open_supplier_packages":0,"records":list(fresh.values())}
    save(root/"GTA_RADAR_FEDERAL_NEWS_REVIEW.json",payload)
    return {k:v for k,v in payload.items() if k!="records"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--days",type=int,default=30)
    a=p.parse_args()
    print(json.dumps(run(a.results,days=a.days),indent=2))
