"""No-key GDELT news discovery; publisher content requires separate explicit rights.
Review only; no buyer, procurement, publication or project verification.
"""
import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

API = "https://api.gdeltproject.org/api/v2/doc/doc"
ATTRIBUTION = "The GDELT Project — https://www.gdeltproject.org/"
MAX_QUERIES = 30
MAX_RESULTS = 4
MAX_FETCHES = 12
CACHE_HOURS = 24

def clean(value):
    return " ".join(re.findall(r"[\w]+", str(value or ""), re.UNICODE)).strip()

def normalize(value):
    return clean(value).casefold()

def safe_url(url):
    try:
        p = urlsplit(url)
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password and p.port in (None,443) and not p.fragment
    except (ValueError, TypeError, AttributeError):
        return False

def query_for(row):
    city = clean(row.get("city"))
    addr = clean(str(row.get("address_or_company_site_unverified") or "").split(";")[0])
    ident = clean(row.get("source_project_id"))
    company = clean(row.get("company_source_claim"))
    if not city or len(city)>80:
        return ""
    # Parcel OBJECTID is not a permit identifier.
    if row.get("city") == "Welland" or row.get("evidence_kind"):
        ident = ""
    # Prefer a named company for contact discovery; an address is essential
    # when the company is unknown. Generic announcement IDs are not permits.
    if ident.upper().startswith(("OFFICIAL ANNOUNCEMENT", "FULLTEXT", "FEDDEV ALL40")):
        ident = ""
    term = company if len(company)>=5 else addr if len(addr)>=8 else ident if len(ident)>=7 else ""
    if not term:
        return ""
    return f'"{term[:140]}" "{city}" Ontario'

class Client:
    def __init__(self):
        import requests
        self.session=requests.Session()
        self.session.trust_env=False
        self.last=None

    def __call__(self, query):
        if self.last is not None:
            time.sleep(max(0,6-(time.monotonic()-self.last)))
        self.last=time.monotonic()
        with self.session.get(API,params={"query":query,"mode":"artlist","format":"json",
                    "timespan":"3m","maxrecords":MAX_RESULTS,"sort":"HybridRel"},
                    timeout=(8,25),allow_redirects=False,stream=True) as r:
            if r.status_code!=200:
                raise RuntimeError("GDELT_HTTP_"+str(r.status_code))
            data=bytearray()
            for chunk in r.iter_content(32768):
                data.extend(chunk)
                if len(data)>1_000_000:
                    raise ValueError("GDELT_RESPONSE_TOO_LARGE")
            obj=json.loads(data)
            if not isinstance(obj.get("articles"),list):
                raise ValueError("GDELT_INVALID_RESPONSE")
            return obj["articles"]

def search(rows, cache_dir, *, approvals=None, client=None, fetcher=None, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    root=Path(cache_dir)
    root.mkdir(parents=True,exist_ok=True)
    approvals=approvals or {}
    client=client or Client()
    evidence={}
    stats=dict(provider="GDELT_DOC",attribution=ATTRIBUTION,queries=0,cache_hits=0,
               failures=0,metadata_matches=0,publisher_fetches=0,publisher_matches=0,
               publisher_permission_held=0,unsearched=0,paid_calls=0,verified_buyers=0)
    failed=False
    consecutive_failures=0
    stats["provider_circuit_open"]=False
    stats["query_failures"]=[]
    queries={}
    pages={}
    for row in rows:
        query=query_for(row)
        if not query:
            stats["unsearched"]+=1
            continue
        if query not in queries:
            path=root/(hashlib.sha256(query.encode()).hexdigest()+".json")
            articles=None
            if path.is_file() and not path.is_symlink() and path.stat().st_size<1_000_000:
                try:
                    old=json.loads(path.read_text(encoding="utf-8"))
                    age=now-dt.datetime.fromisoformat(old["retrieved_at"])
                    if dt.timedelta(0)<=age<dt.timedelta(hours=CACHE_HOURS) and isinstance(old["articles"],list):
                        articles=old["articles"]
                        stats["cache_hits"]+=1
                except (OSError,ValueError,KeyError,TypeError):
                    pass
            if articles is None:
                if failed or stats["queries"]>=MAX_QUERIES:
                    stats["unsearched"]+=1
                    continue
                stats["queries"]+=1
                try:
                    raw=client(query)
                    articles=[{"url":a["url"],"title":str(a.get("title",""))[:240],
                               "seen_date":str(a.get("seendate",""))[:32]}
                              for a in raw[:MAX_RESULTS] if isinstance(a,dict) and safe_url(a.get("url"))]
                    tmp=path.with_suffix(".tmp")
                    tmp.write_text(json.dumps({"retrieved_at":now.isoformat(),"articles":articles}),encoding="utf-8")
                    tmp.replace(path)
                except (OSError,RuntimeError,ValueError,TypeError,AttributeError,KeyError) as exc:
                    stats["failures"]+=1
                    consecutive_failures+=1
                    reason=str(exc)[:100]
                    stats["query_failures"].append({"candidate_id":row["id"],"error_type":type(exc).__name__,"reason":reason})
                    # Respect explicit rate limits or access denial. A single
                    # malformed query/timeout must not starve the whole list.
                    failed=any(code in reason for code in ("429","403","401")) or consecutive_failures>=3
                    stats["provider_circuit_open"]=failed
                    continue
                consecutive_failures=0
            queries[query]=articles
        matches=[]
        seen=set()
        for a in queries[query]:
            url=a.get("url")
            if not safe_url(url) or url in seen:
                continue
            seen.add(url)
            item=dict(id=f'F{row["id"][1:]}-{len(matches)+1}',candidate_id=row["id"],url=url,
                      title=a.get("title",""),provider_seen_date=a.get("seen_date",""),
                      provider=ATTRIBUTION,match_state="DISCOVERY_METADATA_ONLY_UNVERIFIED",
                      publication=False)
            stats["metadata_matches"]+=1
            ap=approvals.get(url,{})
            if not isinstance(ap,dict) or ap.get("automated_fetch_allowed") is not True or ap.get("internal_research_reuse_allowed") is not True or not str(ap.get("rights_evidence","")).strip():
                stats["publisher_permission_held"]+=1
            elif url in pages or stats["publisher_fetches"]<MAX_FETCHES:
                try:
                    if url not in pages:
                        if fetcher is None:
                            from gta_ontario_municipal_document_collector import Fetcher
                            fetcher=Fetcher()
                        stats["publisher_fetches"]+=1
                        raw,mime=fetcher(url,2_000_000)
                        if mime not in ("text/html","application/xhtml+xml"):
                            raise ValueError("NOT_HTML")
                        from gta_source_evidence_intake import Visible
                        parser=Visible()
                        parser.feed(raw.decode("utf-8",errors="replace"))
                        pages[url]=" ".join(" ".join(parser.parts).split())
                    page=pages[url]
                    norm=normalize(page)
                    city=normalize(row.get("city"))
                    address=normalize(str(row.get("address_or_company_site_unverified") or "").split(";")[0])
                    ident=normalize(row.get("source_project_id")) if row.get("city")!="Welland" else ""
                    # Require city plus literal address or non-parcel application ID.
                    anchor=next((x for x in (address,ident) if len(x)>=8 and f" {x} " in f" {norm} "), "")
                    if city and f" {city} " in f" {norm} " and anchor:
                        # Exact excerpts, not generated summaries; preserve separate match state.
                        tokens=anchor.split()
                        pattern=r"\b"+r"[^\w]+".join(re.escape(t) for t in tokens)+r"\b"
                        hit=re.search(pattern,page,re.I)
                        if hit:
                            item.update(excerpt=page[max(0,hit.start()-250):hit.end()+650],
                                        match_state="PUBLISHER_TEXT_IDENTITY_MATCH_REVIEW_ONLY",
                                        rights_evidence=str(ap["rights_evidence"])[:250])
                            stats["publisher_matches"]+=1
                except (OSError,RuntimeError,ValueError,TypeError,AttributeError,KeyError):
                    item["fetch_status"]="PUBLISHER_FETCH_HELD"
            matches.append(item)
        evidence[row["id"]]=matches
    stats["candidates_searched"]=len(evidence)
    stats["candidates_with_results"]=sum(bool(v) for v in evidence.values())
    stats["unsearched"]=len(rows)-len(evidence)
    return evidence,stats
