"""Free federal news Atom review collector. No paid AI or publication."""
from __future__ import annotations
import argparse,datetime as dt,hashlib,json,re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from gta_official_industrial_announcement_monitor import _http,_entries,_clean,_when
from gta_industrial_fulltext_discovery import _page,_date_from_article
ROOT=Path(__file__).resolve().parent
CONFIG=ROOT/"config/federal_commercial_news_feeds.json"
GEO=re.compile(r"\b(?:Ontario|Sudbury|Timmins|Thunder Bay|North Bay|Sault Ste\.? Marie|Kenora|Dryden|Red Lake|Toronto|Brampton|Mississauga|Hamilton|Windsor|Oshawa|Kingston|Ottawa|London|Sarnia|Kitchener|Waterloo|Guelph|Barrie|Brantford|Pickering|Darlington|Port Hope|Chalk River|Bruce County|Niagara)\b",re.I)
ASSET=re.compile(r"\b(?:manufactur\w*|plant|facilit\w*|mine|mining|mill|industrial|equipment|infrastructure|transmission|substation|nuclear|reactor|pipeline|railway|water treatment|wastewater|battery|processing|warehouse|port|data cent\w*)\b",re.I)
ACTION=re.compile(r"\b(?:invest\w*|fund\w*|expan\w*|construct\w*|approv\w*|licen[cs]\w*|moderniz\w*|upgrad\w*|commission\w*|procure\w*|contract|financ\w*|feasibility|capacity|refurbish\w*)\b",re.I)
HOSTS={"www.canada.ca","canada.ca","fednor.canada.ca","housing-infrastructure.canada.ca","infrastructure.gc.ca","www.infrastructure.gc.ca","www.cer-rec.gc.ca","cer-rec.gc.ca","www.cnsc-ccsn.gc.ca","cnsc-ccsn.gc.ca","www.nuclearsafety.gc.ca","nuclearsafety.gc.ca","cib-bic.ca","www.cib-bic.ca","ised-isde.canada.ca","natural-resources.canada.ca","www.nrcan.gc.ca","nrcan.gc.ca"}
MAX_ARTICLE_BYTES=1_500_000
def article_allowed(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname in HOSTS and p.port in {None,443} and not p.username and not p.password and bool(p.path.strip("/"))
class ArticleRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not article_allowed(newurl):raise ValueError("Unapproved article redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch_article(url):
    if not article_allowed(url):raise ValueError("Unapproved article URL")
    req=Request(url,headers={"User-Agent":"ComIntel-Official-News-Review/1.0","Accept":"text/html","Accept-Encoding":"identity"})
    with build_opener(ArticleRedirect()).open(req,timeout=16) as resp:
        if not article_allowed(resp.geturl()):raise ValueError("Unapproved article destination")
        data=resp.read(MAX_ARTICLE_BYTES+1)
        if len(data)>MAX_ARTICLE_BYTES:raise ValueError("Article exceeds size bound")
        return data
def parse_feed(data):
    """Repair only the observed malformed HTML nonbreaking-space entity.
    Unknown entities and other invalid XML still fail closed.
    """
    try:return ET.fromstring(data),0
    except ET.ParseError:
        repaired,count=re.subn(rb"&nbsp;",b"&#160;",data)
        if not count:raise
        return ET.fromstring(repaired),count
CER_DIRECT_RSS = "https://www.cer-rec.gc.ca/rss/rssfd.aspx?l=e&c=catNR"

def fetch_cer_feed(url):
    if url != CER_DIRECT_RSS:
        raise ValueError("Unexpected CER feed URL")
    request = Request(url, headers={"User-Agent": "ComIntel-Official-News-Review/1.0",
                                   "Accept": "application/rss+xml,application/xml,text/xml"})
    with build_opener(ArticleRedirect()).open(request, timeout=16) as response:
        if response.geturl() != CER_DIRECT_RSS:
            raise ValueError("Unexpected CER feed destination")
        data = response.read(MAX_ARTICLE_BYTES + 1)
    if len(data) > MAX_ARTICLE_BYTES:
        raise ValueError("CER feed exceeds size bound")
    return data

def recover_entries(data,article_fetcher):
    """Parse all returned items, resolving undated links from original articles."""
    root,repairs=parse_feed(data)
    if root.tag.rsplit("}",1)[-1] not in {"feed","rss","RDF"}:
        raise ValueError("Not a recognized feed")
    entries=[];stats={"feed_items":0,"undated_items":0,"article_dates_recovered":0,"article_date_failures":0,"rejected_links":0,"duplicate_links":0,"nbsp_entity_repairs":repairs}
    seen=set()
    for node in root.iter():
        if node.tag.rsplit("}",1)[-1] not in {"entry","item"}:continue
        stats["feed_items"]+=1
        fields={};link=""
        for child in node:
            name=child.tag.rsplit("}",1)[-1]
            if name=="link":
                if child.attrib.get("rel","alternate")=="alternate":
                    link=child.attrib.get("href") or (child.text or "").strip()
            else:fields.setdefault(name," ".join(child.itertext()).strip())
        if not link:link=fields.get("id","")
        if not article_allowed(link):
            stats["rejected_links"]+=1;continue
        if link in seen:
            stats["duplicate_links"]+=1;continue
        seen.add(link)
        title=_clean(fields.get("title",""))
        body=_clean(fields.get("summary") or fields.get("description") or fields.get("content") or "")
        day=_when(fields.get("published") or fields.get("pubDate") or fields.get("issued") or "")
        basis="FEED_PUBLISHER_REPORTED"
        if day is None:
            stats["undated_items"]+=1
            try:
                p=_page(article_fetcher(link))
                # Do not accept generic time_datetime: it may be modified time.
                for key in ("time_datetime","date"):
                    p.meta.pop(key,None)
                day,basis=_date_from_article(p)
                if day is None:raise ValueError("No original article date")
                body=p.article_text
                title=p.heading.strip() or title
                stats["article_dates_recovered"]+=1
            except Exception:
                stats["article_date_failures"]+=1;continue
        if title:entries.append({"url":link,"title":title,"body":body,"publisher_date":day.isoformat(),"date_basis":basis})
    return entries,stats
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
    return {"signal_id":hashlib.sha256(url.encode()).hexdigest()[:24],"source_url":url,"title":e["title"],"publisher_reported_date":str(day),"publisher_date_basis":e.get("date_basis","FEED_PUBLISHER_REPORTED"),"location_mentioned":geo.group(0) if geo else "Ontario source filter only","source_ids":[source],"classification":"FEDERAL_NEWS_RESEARCH_ONLY","project_location_verified":False,"buyer_verified":False,"open_supplier_package_verified":False,"publication":False}
def save(path,payload):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)
def run(results,*,today=None,days=30,fetcher=None,article_fetcher=None,config=CONFIG):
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
            entries,stats=recover_entries((fetcher or _http)(f["endpoint"]),article_fetcher or fetch_article)
            if not entries and sid == "CER" and fetcher is None:
                # Official CER-published RSS is a separate fallback, not a date guess.
                # Keep original Atom health available even if the fallback fails.
                atom_stats = stats
                try:
                    entries, stats = recover_entries(fetch_cer_feed(CER_DIRECT_RSS), article_fetcher or fetch_article)
                    stats["fallback_source"] = "CER_OFFICIAL_RSS"
                    stats["original_atom_health"] = atom_stats
                except (OSError, ValueError, ET.ParseError) as exc:
                    stats = dict(atom_stats, fallback_status="HELD", fallback_error_type=type(exc).__name__)
            if not entries:
                health[sid]={"status":"NO_DATED_ENTRIES","items":0,**stats};continue
            health[sid]={"status":"PARSED_DATED_ENTRIES","items":len(entries),**stats}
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
