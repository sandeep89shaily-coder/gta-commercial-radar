"""Opt-in daily orchestration of free public-source review lanes; no publication."""
from __future__ import annotations
import datetime as dt,json,os
from pathlib import Path
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from gta_federal_commercial_news import run as news
from gta_federal_grant_intelligence import run as grants
from gta_lobbying_intelligence_review import run as lobbying
from gta_official_project_snapshot_review import run as snapshot
from gta_corporate_source_readiness import run as readiness
from gta_free_dataset_cache import refresh as refresh_grants
from gta_iaac_live_inventory import run as iaac_live
from gta_federal_news_commercial_review import run as news_review
from gta_official_source_diagnostic import run as diagnose_official
ROOT=Path(__file__).resolve().parent
def save(path,data):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(path)
def run_daily(results,*,day=None):
    base={"publication":False,"paid_services":False,"outreach_authorized":False}
    if os.environ.get("COMINTEL_FREE_SOURCES_ENABLE")!="1":
        return dict(base,status="DISABLED_PENDING_LIVE_VALIDATION")
    if day is None:
        try:day=dt.datetime.now(ZoneInfo("America/Toronto")).date()
        except ZoneInfoNotFoundError:return dict(base,status="HELD_MISSING_TORONTO_TZDATA")
    root=Path(results).resolve()/"FREE_CORPORATE_SOURCE_REVIEW"
    if root.is_relative_to(ROOT/"website"):raise ValueError("Private review directory required")
    root.mkdir(parents=True,exist_ok=True)
    marker=root/"GTA_RADAR_FREE_SOURCE_DAILY_STATUS.json"
    previous=json.loads(marker.read_text(encoding="utf-8")) if marker.exists() else {}
    if previous.get("day")==str(day):
        return dict(previous,reused_same_day_status=True,collection_performed_this_run=False)
    summary=dict(base,day=str(day),status="STARTED",sources={},collection_performed_this_run=False)
    save(marker,summary)
    def lane(name,operation):
        try:summary["sources"][name]=operation()
        except Exception as exc:summary["sources"][name]={"status":"HELD","error_type":type(exc).__name__}
        save(marker,summary)
    def local(name,envs,operation):
        values=[os.environ.get(e,"").strip() for e in envs]
        if not all(values):
            summary["sources"][name]={"status":"LOCAL_INPUT_NOT_CONFIGURED","required_environment":envs}
            return
        paths=[Path(v).expanduser().resolve() for v in values]
        if not all(p.is_file() for p in paths):
            summary["sources"][name]={"status":"LOCAL_INPUT_MISSING"}
            return
        # Source files stay outside the review archive. Source dates and
        # agreement dates cannot prove snapshot download freshness.
        lane(name,lambda:operation(*paths))
    if os.environ.get("COMINTEL_FEDERAL_NEWS_ENABLE")=="1":
        lane("federal_news",lambda:news(root/"federal_news",today=day))
        if summary["sources"]["federal_news"].get("status") in {"ALL_FEEDS_PARSED","PARTIAL_FEEDS_PARSED"}:
            lane("federal_news_commercial_review",lambda:news_review(root/"federal_news"))
    else:summary["sources"]["federal_news"]={"status":"DISABLED_PENDING_LIVE_VALIDATION"}
    cache=os.environ.get("COMINTEL_GRANTS_CACHE","").strip()
    # Desktop launcher explicitly opts in; cache belongs to the actual workspace,
    # never the exported results or the repository website.
    if not cache and os.environ.get("COMINTEL_DESKTOP_DEFAULTS")=="1":
        cache=str(Path(results).resolve().parent/"FEDERAL_GRANTS_CACHE")
    if os.environ.get("COMINTEL_GRANTS_AUTO_DOWNLOAD")=="1" and cache:
        cache_path=Path(cache).expanduser().resolve()
        if cache_path.is_relative_to(Path(results).resolve()):
            summary["sources"]["grants_download"]={"status":"CACHE_INSIDE_RESULTS_HELD"}
        else:
            lane("grants_download",lambda:refresh_grants(cache_path))
        download=summary["sources"]["grants_download"]
        if not os.environ.get("COMINTEL_GRANTS_CSV","").strip() and download.get("cache_available"):
            lane("federal_grants",lambda:grants(cache_path/"grants.csv",root/"grants",today=day))
        else:
            local("federal_grants",["COMINTEL_GRANTS_CSV"],lambda p:grants(p,root/"grants",today=day))
    else:
        summary["sources"]["grants_download"]={"status":"AUTO_DOWNLOAD_NOT_CONFIGURED"}
        local("federal_grants",["COMINTEL_GRANTS_CSV"],lambda p:grants(p,root/"grants",today=day))
    local("lobbying",["COMINTEL_LOBBYING_NORMALIZED_CSV","COMINTEL_LOBBYING_WATCHLIST_CSV"],lambda p,w:lobbying(p,w,root/"lobbying",today=day))
    for name,prefix in (("HICC_PROJECTS","COMINTEL_HICC"),("IAAC_ASSESSMENTS","COMINTEL_IAAC")):
        local(name,[prefix+"_CSV",prefix+"_MAPPING"],lambda p,m:snapshot(name,p,m,root/"snapshots",observed=str(day)))
    if os.environ.get("COMINTEL_IAAC_LIVE_ENABLE")=="1":
        # The operator enabled live federal sources. Capture only HICC headers
        # and dictionary when configuration is missing, not unreviewed project data.
        if summary["sources"]["HICC_PROJECTS"].get("status") in {"LOCAL_INPUT_NOT_CONFIGURED", "LOCAL_INPUT_MISSING"}:
            lane("hicc_schema_diagnostic",lambda: diagnose_official(
                root/"GTA_RADAR_HICC_SCHEMA_DIAGNOSTIC.json",
                source_names=("HICC_CSV", "HICC_FORECAST_CSV", "HICC_DICTIONARY")))
        lane("iaac_live",lambda:iaac_live(root/"iaac_live",day=str(day)))
    else:summary["sources"]["iaac_live"]={"status":"DISABLED_NOT_OPTED_IN"}
    lane("licensed_feed_readiness",lambda:dict(readiness(),status="CONFIGURATION_AUDITED_NO_LIVE_ACCESS"))
    summary["status"]="REVIEW_LANES_EVALUATED"
    summary["collection_performed_this_run"]=summary["sources"]["federal_news"].get("status") in {"ALL_FEEDS_PARSED","PARTIAL_FEEDS_PARSED","NO_FEEDS_PARSED"} or summary["sources"]["iaac_live"].get("status") in {"ALL_LAYERS_REVIEW_READY","PARTIAL_OR_EMPTY_SNAPSHOT_HELD"}
    summary["lifecycle_updates_applied"]=False
    summary["local_snapshot_freshness_verified"]=False
    save(marker,summary)
    return summary
