"""Consolidate repeated SEC excerpts while preserving all underlying evidence IDs."""
from __future__ import annotations
import argparse,csv,hashlib,json,re,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BACKGROUND=re.compile(r"^(?:Alamos is a Canadian-based intermediate gold producer|Mayfair Gold is a Canadian development-stage gold company)\b",re.I)
REFERENCE=re.compile(r"\bNI 43-101 Technical Report and Pre-Feasibility Study\b",re.I)

def norm(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().split())

def qualification(row):
    text=row["evidence_excerpt"]
    if row["cik"]=="70145" and re.search(r"\bNew York and Pennsylvania\b",text,re.I) and re.search(r"\bNiagara River\b",text,re.I):
        return "NON_ONTARIO_CONTEXT_HELD"
    if BACKGROUND.search(text):return "BACKGROUND_VERIFY_MILESTONE"
    if REFERENCE.search(text):return "TECHNICAL_REFERENCE_VERIFY_EVENT"
    return "CANDIDATE_DEVELOPMENT_REVIEW"

def build(rows):
    if any(not all(r.get(k) for k in ("signal_id","cik","accession","source_url","evidence_excerpt")) for r in rows):
        raise ValueError("Missing required source identity")
    if len({r["signal_id"] for r in rows})!=len(rows):raise ValueError("Duplicate raw signal identity")
    buckets={};groups=[]
    for row in sorted(rows,key=lambda r:(-len(norm(r["evidence_excerpt"])),r["signal_id"])):
        text=norm(row["evidence_excerpt"])
        status=qualification(row)
        # Exact repeats across filings, or near-identical truncated prefixes.
        # Never merge differing numbers or other non-prefix text.
        key=(row["cik"],status,text[:120])
        candidates=buckets.setdefault(key,[])
        found=next((g for g in candidates if g[0]==text or (len(text)>=120 and len(text)>=0.9*len(g[0]) and g[0].startswith(text))),None)
        if found is None:
            ident=hashlib.sha256((row["cik"]+"|"+text).encode()).hexdigest()[:24]
            item={"group_id":ident,"cik":row["cik"],"company":row.get("company"),"qualification":status,"representative_excerpt":row["evidence_excerpt"],"evidence_refs":[],"publication":False,"verified_project_event":False,"open_supplier_package_verified":False}
            found=(text,item);candidates.append(found);groups.append(item)
        found[1]["evidence_refs"].append({k:row.get(k) for k in ("signal_id","accession","source_url","filing_date","pdf_page_number","location_mentioned")})
    groups.sort(key=lambda g:(g["qualification"]!="CANDIDATE_DEVELOPMENT_REVIEW",g["cik"],g["group_id"]))
    counts={}
    for g in groups:counts[g["qualification"]]=counts.get(g["qualification"],0)+1
    return {"status":"CONSOLIDATED_REVIEW_READY","raw_signal_count":len(rows),"excerpt_group_count":len(groups),"duplicate_or_prefix_count":len(rows)-len(groups),"qualification_counts":counts,"publication":False,"verified_project_events":0,"groups":groups}

def run(results):
    root=Path(results).resolve()
    if root.is_relative_to(ROOT/"website"):raise ValueError("Private review only")
    with (root/"GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv").open(encoding="utf-8-sig",newline="") as f:
        data=build(list(csv.DictReader(f)))
    out=root/"GTA_RADAR_CORPORATE_CONSOLIDATED_REVIEW.json"
    tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8");tmp.replace(out)
    return {k:v for k,v in data.items() if k!="groups"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,required=True)
    print(json.dumps(run(p.parse_args().results),indent=2))
