"""Reusable permission-gated Ontario municipal document collector, review only.

Uses existing municipal roster and registry; never promotes documents to leads.
Configure source-specific access and reuse rights outside the repository.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.robotparser import RobotFileParser

from gta_24_city_combined import CITIES as BASE
from gta_four_city_live_daily import CITIES as FOUR
from gta_western_corridor_source_audit import NEW as WEST
from gta_ontario_expansion_daily import GROUPS
from gta_municipal_platform_registry import build
from gta_ontario_alternative_documents import SOURCES, Page, safe_url, write
from toronto_pdf_download import public_dns, AGENT
from toronto_tmmis_documents import extract_local_pdf

CITIES = tuple(dict.fromkeys((*BASE, *FOUR, *WEST, *GROUPS)))
MAX_BYTES = 15_000_000
MAX_INDEX = 2_000_000
MAX_DOCS = 6
MAX_RUN_REQUESTS = 120
DOC_WORDS = re.compile(r"agenda|minutes|staff.report|planning|development|public.notice|committee|decision", re.I)
NOISE = re.compile(r"calendar|schedule|privacy|accessibility|complaint|protocol|guide|contact", re.I)
FILE_ROUTE = re.compile(r"(?:\.pdf$|/filestream\.ashx$|/document/\d+/?$)", re.I)
MEETING_ROUTE = re.compile(r"(?:/meeting(?:information)?\.aspx$|/meeting\.aspx$)", re.I)

def registry(extra=()):
    rows = {r["source_id"]: {"city":r["city"], "url":r["official_index_url"],
             "platform":r["platform"]} for r in build()["sources"]}
    for key,(kind,city,url) in SOURCES.items():
        if city in CITIES:
            rows["alternative_"+key] = dict(city=city,url=url,platform=kind)
    for key,city,url,platform in (
        ("orillia_documents","Orillia","https://orillia.civicweb.net/filepro/documents/","CIVICWEB"),
        ("fort_erie_escribe","Fort Erie","https://pub-forterie.escribemeetings.com/","ESCRIBE"),
        ("thunder_bay_escribe","Thunder Bay","https://pub-thunderbay.escribemeetings.com/","ESCRIBE"),
    ):
        rows[key] = dict(city=city,url=url,platform=platform)
    for row in extra:
        key=row["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",key) or key in rows:
            raise ValueError("INVALID_OR_DUPLICATE_SOURCE_ID")
        if row["city"] not in CITIES or not str(row.get("official_evidence","")).startswith("https://"):
            raise ValueError("CITY_OR_OFFICIAL_SOURCE_EVIDENCE_MISSING")
        rows[key]=dict(city=row["city"],url=safe_url(row["url"]),platform=str(row.get("platform","HTML")))
    return rows

def permitted_source(meta, approval):
    return (isinstance(approval,dict) and approval.get("index_url")==meta["url"]
        and approval.get("automated_index_allowed") is True
        and bool(str(approval.get("rights_evidence") or "").strip()))

def allowed_document(url, approval):
    """Exact URLs or explicitly approved host/path boundaries; not host suffixes."""
    if approval.get("automated_document_allowed") is not True or approval.get("internal_research_reuse_allowed") is not True:
        return False
    p=urlsplit(safe_url(url))
    decoded=unquote(p.path)
    if decoded!=p.path or "\\" in decoded or any(part in (".","..") for part in decoded.split("/")):
        return False
    if url in approval.get("document_urls",[]):
        return True
    for route in approval.get("document_routes",[]):
        prefix=route.get("path_prefix","")
        if (p.hostname==route.get("host") and prefix.startswith("/") and prefix!="/"
            and (p.path==prefix.rstrip("/") or p.path.startswith(prefix.rstrip("/")+"/"))):
            return True
    return False

def candidates(html, index):
    found={}
    for title,href in Page(html).links:
        if not href or not title or NOISE.search(title):
            continue
        try:
            url=safe_url(urljoin(index,href))
            path=urlsplit(url).path
        except ValueError:
            continue
        if url!=index and DOC_WORDS.search(title+" "+path) and (FILE_ROUTE.search(path) or MEETING_ROUTE.search(path)):
            found.setdefault(url,title[:240])
    return list(found.items())

class Fetcher:
    """No redirects, no private hosts, bounded sequential requests, strict robots."""
    def __init__(self):
        import requests
        self.session=requests.Session()
        self.session.trust_env=False
        self.session.headers.update({"User-Agent":AGENT})
        self.last={}
        self.robots={}
        self.count=0

    def raw(self,url,limit):
        p=urlsplit(safe_url(url))
        if not public_dns(p.hostname):
            raise PermissionError("NONPUBLIC_OR_UNAVAILABLE_DNS")
        if self.count>=MAX_RUN_REQUESTS:
            raise RuntimeError("RUN_REQUEST_LIMIT")
        time.sleep(max(0,1-(time.monotonic()-self.last.get(p.hostname,0))))
        self.count+=1
        self.last[p.hostname]=time.monotonic()
        with self.session.get(url,timeout=(8,20),allow_redirects=False,stream=True) as r:
            if r.status_code!=200 or r.url!=url:
                raise PermissionError("HTTP_OR_REDIRECT_"+str(r.status_code))
            data=bytearray()
            for chunk in r.iter_content(65536):
                data.extend(chunk)
                if len(data)>limit:
                    raise ValueError("RESPONSE_TOO_LARGE")
            return bytes(data),r.headers.get("Content-Type","").split(";",1)[0].lower()

    def __call__(self,url,limit):
        p=urlsplit(safe_url(url))
        if p.hostname not in self.robots:
            raw,_=self.raw("https://"+p.netloc+"/robots.txt",250_000)
            if not raw.strip():
                raise PermissionError("ROBOTS_UNVERIFIED")
            rules=RobotFileParser()
            rules.parse(raw.decode("utf-8",errors="strict").splitlines())
            self.robots[p.hostname]=rules
        rules=self.robots[p.hostname]
        if not rules.can_fetch(AGENT,url):
            raise PermissionError("ROBOTS_DENIED")
        delay=rules.crawl_delay(AGENT)
        rate=rules.request_rate(AGENT)
        if rate and rate.requests>0:
            delay=max(delay or 0,rate.seconds/rate.requests)
        if delay:
            if delay>20:
                raise PermissionError("CRAWL_DELAY_REQUIRES_SEPARATE_SCHEDULING")
            time.sleep(max(0,delay-(time.monotonic()-self.last.get(p.hostname,0))))
        return self.raw(url,limit)

def extract_pdf(raw):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/"document.pdf"
        path.write_bytes(raw)
        return extract_local_pdf(path)["pages"]

def run(output, approvals, *, extra=(), fetcher=None, extractor=extract_pdf, now=None):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    now=now or dt.datetime.now(dt.timezone.utc)
    at=now.isoformat()
    sources=registry(extra)
    ledger_path=out/"DOCUMENT_REVISION_LEDGER.json"
    ledger=json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {}
    if not isinstance(ledger,dict):
        raise ValueError("INVALID_REVISION_LEDGER")
    statuses={c:{"city":c,"sources":0,"approved":0,"fetched_documents":0,
                 "changed_documents":0,"text_documents":0,"ocr_pages":0,
                 "errors":0,"publication":False,"local_application_coverage":False}
              for c in CITIES}
    reports={};pending=[];seen_content=set();permission_tasks=[]
    fetcher=fetcher or Fetcher()
    for key,meta in sources.items():
        city=meta["city"];s=statuses[city];s["sources"]+=1
        ap=approvals.get(key,{})
        item=dict(city=city,index_url=meta["url"],status="INDEX_PERMISSION_REQUIRED",
                  discovered=0,document_permission_required=0,errors=[])
        reports[key]=item
        if not permitted_source(meta,ap):
            permission_tasks.append(dict(city=city,source_id=key,index_url=meta["url"],
                permission_type="INDEX_ACCESS_AND_REUSE",requested_url=meta["url"],
                status="PUBLISHER_PERMISSION_OR_LICENCE_EVIDENCE_REQUIRED",publication=False))
            continue
        s["approved"]+=1
        try:
            raw,mime=fetcher(meta["url"],MAX_INDEX)
            if mime not in ("text/html","application/xhtml+xml"):
                raise ValueError("INDEX_NOT_HTML")
            queue=candidates(raw.decode("utf-8",errors="replace"),meta["url"])
            item["status"]="INDEX_FETCHED_REFERENCES" if queue else "INDEX_FETCHED_NO_MATCHING_LINKS"
            item["discovered"]=len(queue)
        except Exception as e:
            item["status"]="INDEX_FAILED";s["errors"]+=1
            item["errors"].append(str(e)[:150]);continue
        visited=set();attempts=0
        while queue and attempts<MAX_DOCS:
            url,title=queue.pop(0)
            if url in visited:
                continue
            visited.add(url)
            if not allowed_document(url,ap):
                item["document_permission_required"]+=1
                permission_tasks.append(dict(city=city,source_id=key,index_url=meta["url"],
                    permission_type="DOCUMENT_FETCH_AND_INTERNAL_REUSE",requested_url=url,title=title,
                    status="PUBLISHER_PERMISSION_OR_LICENCE_EVIDENCE_REQUIRED",publication=False))
                continue
            attempts+=1
            try:
                raw,mime=fetcher(url,MAX_BYTES)
                if mime in ("text/html","application/xhtml+xml") and MEETING_ROUTE.search(urlsplit(url).path):
                    queue.extend(candidates(raw.decode("utf-8",errors="replace"),url))
                    continue
                if mime not in ("application/pdf","application/octet-stream") or not raw.startswith(b"%PDF-"):
                    raise ValueError("NOT_VALID_PDF_RESPONSE")
                sha=hashlib.sha256(raw).hexdigest()
                ident=hashlib.sha256((city+"|"+url).encode()).hexdigest()
                old=ledger.get(ident,{})
                if old.get("sha256")==sha and old.get("extracted") is True:
                    s["fetched_documents"]+=1
                    s["text_documents"]+=int(old.get("text_present",False))
                    s["ocr_pages"]+=old.get("ocr_pages",0)
                    old["last_seen"]=at;continue
                pages=extractor(raw)
                if not isinstance(pages,list) or not pages:
                    raise ValueError("NO_PDF_PAGES")
                missing=[p["page"] for p in pages if not str(p.get("text","")).strip()]
                text_present=any(str(p.get("text","")).strip() for p in pages)
                s["fetched_documents"]+=1;s["changed_documents"]+=1
                s["text_documents"]+=int(text_present);s["ocr_pages"]+=len(missing)
                evidence=dict(city=city,source_id=key,source_url=url,index_url=meta["url"],
                    title=title,sha256=sha,previous_sha256=old.get("sha256"),
                    observation="REVISION" if old else "FIRST_OBSERVED",
                    first_seen=old.get("first_seen",at),retrieved_at=at,
                    publication_date=None,publication_date_verified=False,
                    freshness="UNKNOWN_NOT_ELIGIBLE_FOR_PUBLICATION",
                    pages=pages,ocr_pending_pages=missing,publication=False,
                    verified_project=False,verified_buyer=False,
                    status="DOCUMENT_TEXT_REVIEW_ONLY" if text_present else "OCR_REQUIRED")
                # Durable per-revision evidence for later analysis/retry.
                cache=out/"evidence";cache.mkdir(exist_ok=True)
                # Retain exact approved PDF bytes for the deferred OCR lane.
                pdf_cache=cache/(ident+"_"+sha+".pdf")
                if missing and not pdf_cache.exists():
                    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
                        tmp.write(raw);tmp_path=Path(tmp.name)
                    tmp_path.replace(pdf_cache)
                if missing:
                    evidence["ocr_input_path"]=str(pdf_cache)
                write(cache/(ident+"_"+sha+".json"),evidence)
                if (city,sha) not in seen_content:
                    pending.append(evidence);seen_content.add((city,sha))
                ledger[ident]=dict(sha256=sha,first_seen=evidence["first_seen"],last_seen=at,
                    extracted=True,text_present=text_present,ocr_pages=len(missing),city=city,url=url)
            except Exception as e:
                s["errors"]+=1;item["errors"].append(str(e)[:150])
        item["deferred_links"]=len(queue)
    for s in statuses.values():
        s["status"]=("TEXT_RETRIEVED_REVIEW_ONLY" if s["text_documents"] else
            "OCR_REQUIRED" if s["fetched_documents"] else "ACCESS_OR_PARSE_FAILED" if s["errors"] else
            "NO_SOURCE_CONFIGURED" if not s["sources"] else
            "INDEX_PERMISSION_REQUIRED" if not s["approved"] else "NO_DOCUMENT_CONTENT_RETRIEVED")
    write(ledger_path,ledger)
    write(out/"DOCUMENT_REVIEW_QUEUE.json",pending)
    # Explicit, unsent access worklist. No grants are inferred from public
    # availability. Dedup exact source/URL; retain all held candidates.
    permission_tasks=list({(r["source_id"],r["requested_url"],r["permission_type"]):r for r in permission_tasks}.values())
    write(out/"DOCUMENT_PERMISSION_WORKLIST.json",permission_tasks)
    summary=dict(configured_municipalities=len(CITIES),registered_sources=len(sources),
        municipalities=list(statuses.values()),sources=reports,new_or_changed_documents=len(pending),
        permission_tasks=len(permission_tasks),permission_worklist="DOCUMENT_PERMISSION_WORKLIST.json",
        publication=False,verified_projects=0,verified_buyers=0,
        qwen_status="REVIEW_QUEUE_ONLY_NOT_CONNECTED",ocr_status="PENDING_NOT_RUN")
    write(out/"MUNICIPAL_DOCUMENT_STATUS.json",summary)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--permissions",type=Path)
    p.add_argument("--sources",type=Path)
    a=p.parse_args()
    approvals=json.loads(a.permissions.read_text(encoding="utf-8")) if a.permissions else {}
    extra=json.loads(a.sources.read_text(encoding="utf-8")) if a.sources else []
    if not isinstance(approvals,dict) or not isinstance(extra,list):
        p.error("Expected permission object and source list")
    print(json.dumps(run(a.output,approvals,extra=extra),indent=2))

if __name__=="__main__":
    main()
