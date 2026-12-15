"""Bulk, offline-first endpoint discovery; all output is evidence for review only."""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from collections import defaultdict

LEGAL = {"inc", "incorporated", "ltd", "limited", "corp", "corporation", "llc", "lp", "llp"}
GENERIC = {"company", "group", "canada", "ontario", "construction", "engineering", "services", "international", "systems", "industries", "the", "of", "and"}
THIRD_PARTY = {"canada.ca", "gc.ca", "ontario.ca", "github.com", "linkedin.com", "indeed.com", "indeed.ca", "facebook.com", "youtube.com", "sedarplus.ca", "newswire.ca", "globenewswire.com", "businesswire.com", "wikidata.org", "wikipedia.org", "google.com", "comintel.ca"}
CAREER = re.compile(r"(?:^|[./_-])(?:careers?|jobs?|employment|recruitment|vacancies)(?:$|[./_?-])", re.I)
def norm(s):
    return " ".join(str(s).casefold().split())
def tokens(s):
    return re.findall(r"[a-z0-9]+", norm(s))
def host(url):
    try:
        p = urlsplit(url)
        if p.scheme != "https" or p.username or p.password or not p.hostname:
            return ""
        return p.hostname.lower().removeprefix("www.")
    except (ValueError, TypeError):
        return ""
def third_party(h):
    return any(h == x or h.endswith("." + x) for x in THIRD_PARTY)
def name_domain_match(name, h):
    # Deliberately narrow: do not guess domains, split joint ventures or match generic names.
    if not h or third_party(h) or re.search(r"[/;]|\b(?:jv|joint venture|consortium)\b", name, re.I):
        return False
    words = [w for w in tokens(name) if w not in LEGAL]
    distinct = [w for w in words if w not in GENERIC]
    if not distinct or len("".join(distinct)) < 5:
        return False
    slug = "".join(words)
    compact = "".join(distinct)
    labels = h.split(".")[:-1]
    return any(re.sub(r"[^a-z0-9]", "", x) in {slug, compact} for x in labels)

def discover(report, directory_rows=()):
    docs = {d["id"]: d for d in report["documents"]}
    directory = defaultdict(list)
    for row in directory_rows:
        directory[norm(row["name"])].append(row)
    output = []
    for org in report["organizations"]:
        name = org["name"]
        proposed = {}
        def add(url, evidence, kind):
            h = host(url)
            if not h:
                return
            p = proposed.setdefault(url, {"url":url, "host":h, "evidence":[], "kinds":[]})
            if evidence not in p["evidence"]:
                p["evidence"].append(evidence)
            if kind not in p["kinds"]:
                p["kinds"].append(kind)
        for row in org.get("manual_endpoint_review", []):
            for field in ("website", "careers"):
                if row.get(field):
                    add(row[field], {"source":"manual_endpoint_register","reference":row.get("evidence")}, field)
        for docid in org["document_ids"]:
            for url in docs.get(docid, {}).get("evidence_urls", []):
                h = host(url)
                if name_domain_match(name, h):
                    add(url, {"source":"project_document_url","document_id":docid}, "careers" if CAREER.search(urlsplit(url).path) or CAREER.search(h) else "website")
        for row in directory.get(norm(name), []):
            # External data is evidence only; exact name correspondence is not legal identity proof.
            if row.get("website"):
                add(row["website"], {"source":"external_directory","reference":row.get("evidence")}, "website")
            if row.get("careers"):
                add(row["careers"], {"source":"external_directory","reference":row.get("evidence")}, "careers")
        output.append({"name":name,"project_ids":org["project_ids"],"document_ids":org["document_ids"],
                       "candidates":sorted(proposed.values(), key=lambda x:x["url"]),
                       "status":"ENDPOINT_EVIDENCE_REVIEW" if proposed else "UNRESOLVED",
                       "automated_collection_approved":False})
    return {"status":"REVIEW_ONLY_NOT_APPROVED_FOR_FETCH","counts":{
        "candidate_labels":len(output),
        "labels_with_endpoint_evidence":sum(bool(x["candidates"]) for x in output),
        "labels_with_career_evidence":sum(any("careers" in p["kinds"] for p in x["candidates"]) for x in output),
        "unresolved_labels":sum(not x["candidates"] for x in output),
        "approved_sources":0},"organizations":output,
        "limitations":["URLs are leads, not verified ownership, Ontario presence or access permission.",
        "No guessed domains, direct corporate fetches, live job listings or paid APIs.",
        "Directory rows require separate evidence review; no automated company identity merges."]}

def write(report, results, directory_rows=()):
    result = discover(report, directory_rows)
    results = Path(results)
    results.mkdir(parents=True, exist_ok=True)
    path = results / "COMPANY_ENDPOINT_DISCOVERY.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(path)
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--directory",type=Path,help="Optional previously retrieved licensed directory evidence JSON")
    a=p.parse_args()
    report=json.loads((a.results/"COMPANY_ORGANIZATION_REVIEW.json").read_text(encoding="utf-8"))
    rows=json.loads(a.directory.read_text(encoding="utf-8"))["organizations"] if a.directory else []
    print(json.dumps(write(report,a.results,rows)["counts"]))
    return 0
if __name__=="__main__":
    raise SystemExit(main())
