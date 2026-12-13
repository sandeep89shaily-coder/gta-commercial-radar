"""Review federal announcements without deleting raw evidence or verifying procurement."""
from __future__ import annotations
import argparse,collections,json,re
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent

def classify(row):
    title=row["title"]; path=urlsplit(row["source_url"]).path
    if re.search(r"/correctional-service/",path) and re.search(r"^Death of an inmate\b",title,re.I):return "UNRELATED_NOTICE_HELD"
    if re.search(r"\b(?:to deliver remarks|to announce investments|keynote address|highlights government of canada.s investments from budget)\b|^Statement by the Minister",title,re.I):return "ANNOUNCEMENT_OR_POLICY_NOTICE_HELD"
    if re.search(r"\b(?:in Edmonton|in Halifax|in the Atlantic|Naawi[-– ]Oodena)\b",title,re.I):return "NON_ONTARIO_CONTEXT_HELD"
    if re.search(r"\b(?:critical minerals projects|Canada.s forest sector|access to capital|domestic trade programs|protect farmers and food processors|federal forest sector strategy)\b",title,re.I):return "PROGRAM_OR_MULTI_PROJECT_REVIEW"
    return "COMMERCIAL_RESEARCH_REVIEW"

def group_key(row):
    path=urlsplit(row["source_url"]).path
    agency=path.split("/")[2] if path.startswith("/en/") and len(path.split("/"))>2 else urlsplit(row["source_url"]).hostname
    title=row["title"]
    # Observed pairs only, scoped to originating department and reported date.
    for pattern,label in [(r"35 new partnerships to unlock \$15\.7 billion","critical-minerals-35"),(r"drive clean energy, create jobs and spur innovation in the Atlantic","atlantic-clean-energy"),(r"(?:Fifteen businesses in Peel Region|supports growth and competitiveness in Peel Region)","peel-support"),(r"(?:nearly \$52 million to support businesses and organizations in Ottawa|Twenty-five businesses and organizations in Ottawa)","ottawa-support")]:
        if re.search(pattern,title,re.I):return (agency,row["publisher_reported_date"],label)
    return ("url",row["source_url"])

def build(rows):
    groups={}
    for r in rows:
        key=group_key(r); q=classify(r)
        item=groups.setdefault(key,{"qualification":q,"records":[],"publication":False,"verified_project":False,"open_supplier_package_verified":False})
        if item["qualification"]!=q:item["qualification"]="MIXED_CONTEXT_REVIEW"
        item["records"].append(r)
    counts=collections.Counter(g["qualification"] for g in groups.values())
    return {"raw_count":len(rows),"group_count":len(groups),"qualification_counts":dict(counts),"groups":list(groups.values()),"publication":False,"verified_project_count":0}

def run(results):
    root=Path(results).resolve()
    if root.is_relative_to(ROOT/"website"):raise ValueError("Private review only")
    source=root/"GTA_RADAR_FEDERAL_NEWS_REVIEW.json"
    payload=build(json.loads(source.read_text(encoding="utf-8"))["records"])
    out=root/"GTA_RADAR_FEDERAL_NEWS_COMMERCIAL_REVIEW.json"
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(out)
    return {k:v for k,v in payload.items() if k!="groups"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,required=True)
    print(json.dumps(run(p.parse_args().results),indent=2))
