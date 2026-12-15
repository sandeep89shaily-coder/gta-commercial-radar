"""Cached Wikidata official-website leads for explicitly reviewed public names."""
from __future__ import annotations
import datetime as dt
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from gta_company_endpoint_discovery import norm, host, third_party

ENDPOINT = "https://query.wikidata.org/sparql"
AGENT = "ComIntelDirectoryReview/1.0 (https://comintel.ca/; public directory evidence)"
BATCH = 30
TTL = 30
def read(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default
def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)
def query(names):
    # Only exact public English labels. No project details or contact information.
    values = " ".join(json.dumps(n, ensure_ascii=False) + "@en" for n in names)
    sparql = """SELECT DISTINCT ?label ?item ?website WHERE {
      VALUES ?label { """ + values + """ }
      ?item rdfs:label ?label ; wdt:P856 ?website .
    }"""
    body = urllib.parse.urlencode({"query":sparql,"format":"json"}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={
        "User-Agent":AGENT,"Accept":"application/sparql-results+json",
        "Content-Type":"application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=25) as response:
        raw=response.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError("DIRECTORY_RESPONSE_TOO_LARGE")
    return json.loads(raw)["results"]["bindings"]
def refresh(report, approved_names, results, *, fetch=query, max_batches=3, today=None, sleep=time.sleep):
    """Budget requests per run, not lifetime company count. Stop on any provider failure."""
    results=Path(results)
    results.mkdir(parents=True,exist_ok=True)
    path=results/"COMPANY_WIKIDATA_CACHE.json"
    state=read(path, {})
    today=today or dt.date.today()
    available={norm(o["name"]):o["name"] for o in report["organizations"]}
    approved={norm(n):n for n in approved_names if isinstance(n,str) and 2<=len(n)<=120 and n.strip()==n}
    eligible=sorted(set(available)&set(approved))
    def fresh(k):
        try:
            return (today-dt.date.fromisoformat(state[k]["checked"])).days in range(TTL)
        except (KeyError, ValueError, TypeError):
            return False
    pending=[k for k in eligible if not fresh(k)]
    attempted=0
    error=None
    for start in range(0,min(len(pending), BATCH*max_batches),BATCH):
        batch=pending[start:start+BATCH]
        names=[approved[k] for k in batch]
        try:
            bindings=fetch(names)
            found={k:[] for k in batch}
            for row in bindings:
                label=row["label"]["value"]
                k=norm(label)
                qid=row["item"]["value"].rsplit("/",1)[-1]
                url=row["website"]["value"]
                if k not in found or label!=approved[k] or not qid.startswith("Q") or not qid[1:].isdigit():
                    continue
                h=host(url)
                if h and not third_party(h):
                    evidence={"name":available[k],"website":url,"careers":None,
                              "evidence":"https://www.wikidata.org/wiki/"+qid,
                              "status":"DIRECTORY_ASSERTION_NOT_IDENTITY_PROOF"}
                    if evidence not in found[k]:
                        found[k].append(evidence)
            for k in batch:
                state[k]={"checked":today.isoformat(),"rows":found[k]}
            attempted+=len(batch)
            save(path,state)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            error=type(exc).__name__
            break
        if start+BATCH<min(len(pending), BATCH*max_batches):
            sleep(3)
    rows=[]
    ambiguous=0
    for k in eligible:
        if not fresh(k):
            continue
        matches=state[k]["rows"]
        # Multiple Wikidata items are ambiguous: keep them in cache, not endpoint leads.
        if len({r["evidence"] for r in matches})>1:
            ambiguous+=1
            continue
        rows.extend(dict(r,name=available[k]) for r in matches)
    summary={"eligible_public_names":len(eligible),"newly_checked":attempted,
             "cached_checked":sum(fresh(k) for k in eligible),
             "names_with_directory_leads":len({norm(r["name"]) for r in rows}),
             "ambiguous_names":ambiguous,"pending":sum(not fresh(k) for k in eligible),
             "provider_error":error,"approved_sources":0}
    save(results/"COMPANY_WIKIDATA_EVIDENCE.json",{"organizations":rows,"counts":summary})
    return rows,summary
