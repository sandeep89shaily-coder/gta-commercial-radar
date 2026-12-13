"""Match corporate signals against the existing lifecycle register, review only."""
from __future__ import annotations
import argparse, csv, json, re
from pathlib import Path
from gta_corporate_intelligence_collector import save_json

ROOT=Path(__file__).resolve().parent
STOP=set("the and inc ltd limited corporation corp company co canada canadian ontario project phase expansion development construction equipment manufacturing industrial commercial city region new plant facility program procurement replacement upgrade road water hospital systems energy station centre center mining mine capital investment group holdings resources".split())
def tokens(value):
    return set(t for t in re.findall(r"[a-z0-9]+",str(value or "").casefold()) if len(t)>2 and t not in STOP)
def location_matches(mention,project_location):
    # Ontario alone is not specific enough; exact city phrase, not partial token.
    city=" ".join(re.findall(r"[a-z0-9]+",str(mention).casefold()))
    loc=" ".join(re.findall(r"[a-z0-9]+",str(project_location).casefold()))
    return bool(city and city!="ontario" and re.search(r"(?<![a-z0-9])"+re.escape(city)+r"(?![a-z0-9])",loc))
# CIK-specific project review hints from the December 13 live pilot.
# No alias proves site identity, a fresh milestone, or procurement.
ISSUER_PROJECT_HINTS={
    "1823255":("LC-191",r"\b(?:fenn[- ]gib|mayfair gold)\b"),
    "1907184":("LC-018",r"\b(?:refiner\w*|cobalt|nickel)\b"),
    "1641229":("LC-193",r"\b(?:springpole|gold project ni 43-101)\b"),
}
def quality_flags(row):
    text=str(row.get("evidence_excerpt") or "")
    flags=[]
    if re.search(r"\b(?:Alamos is a Canadian-based intermediate gold producer|Mayfair Gold is a Canadian development-stage gold company)\b",text,re.I):
        flags.append("COMPANY_BACKGROUND_VERIFY_MILESTONE")
    if re.search(r"\b(?:Toronto|TORONTO),?\s*(?:Ontario|Nov\.|Dec\.|\()",text[:100],re.I):
        flags.append("PRESS_RELEASE_DATELINE_NOT_SITE")
    if str(row.get("cik"))=="70145" and re.search(r"\bNew York and Pennsylvania\b",text,re.I) and re.search(r"\bNiagara River\b",text,re.I):
        flags.append("NON_ONTARIO_PROJECT_CONTEXT")
    if re.search(r"\bNI 43-101 Technical Report and Pre-Feasibility Study\b",text,re.I):
        flags.append("TECHNICAL_REPORT_REFERENCE_VERIFY_EVENT")
    return flags
def match_signal(row,projects):
    company=tokens(row.get("company"))
    evidence=tokens(row.get("evidence_excerpt"))
    city=row.get("location_mentioned","")
    candidates=[]
    flags=quality_flags(row)
    hint=ISSUER_PROJECT_HINTS.get(str(row.get("cik","")))
    for p in projects:
        name=tokens(p["name"]+" "+p.get("search_name",""))
        locality=tokens(p.get("location"))
        overlap=(name & (company|evidence))-locality-tokens(city)
        issuer_overlap=(name & company)-locality
        specific=location_matches(city,p.get("location",""))
        source=bool(row.get("source_url") and row["source_url"] in p.get("source_urls",[]))
        alias=bool(hint and p["project_id"]==hint[0] and re.search(hint[1],str(row.get("evidence_excerpt") or ""),re.I))
        if "NON_ONTARIO_PROJECT_CONTEXT" in flags or not (alias or source or (specific and len(overlap)>=2)):
            continue
        candidates.append({"project_id":p["project_id"],"project_name":p["name"],"location":p.get("location"),"same_source_url":source,"issuer_project_hint":alias,"specific_location_match":specific,"shared_distinctive_terms":sorted(overlap),"issuer_name_overlap":sorted(issuer_overlap),"qualification":"CANDIDATE_ONLY"})
    candidates.sort(key=lambda m:(-int(m["same_source_url"]),-int(m["specific_location_match"]),-len(m["issuer_name_overlap"]),-len(m["shared_distinctive_terms"]),m["project_id"]))
    return {"signal_id":row["signal_id"],"cik":row.get("cik"),"quality_flags":flags,"company":row.get("company"),"location_mentioned":city,"filing_date":row.get("filing_date"),"source_url":row.get("source_url"),"stage_hint":row.get("stage_hint"),"evidence_excerpt":row.get("evidence_excerpt"),"pdf_page_number":row.get("pdf_page_number"),"candidates":candidates,"status":"NON_ONTARIO_CONTEXT_HELD" if "NON_ONTARIO_PROJECT_CONTEXT" in flags else ("EXISTING_PROJECT_REVIEW" if candidates else "UNMATCHED_REVIEW_REQUIRED"),"confirmed_project_id":None,"publication":False,"open_supplier_package_verified":False,"buyer_verified":False}
def run(results,projects=None,coverage=None):
    root=Path(results).resolve()
    if root.is_relative_to((ROOT/"website").resolve()):
        raise ValueError("Corporate review files cannot be written inside website/")
    if projects is None:
        from gta_lifecycle_public_review import load_projects
        projects,coverage=load_projects()
    coverage=coverage or "CALLER_SUPPLIED_REGISTER"
    if not projects or len({p["project_id"] for p in projects})!=len(projects):
        raise ValueError("Empty or duplicate lifecycle register")
    source=root/"GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv"
    if not source.is_file(): raise FileNotFoundError(source)
    with source.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    if any(not r.get("signal_id") or not r.get("source_url") for r in rows):
        raise ValueError("Missing signal identity or source")
    queue=[match_signal(r,projects) for r in rows]
    # Update-first: likely existing projects before unmatched leads. Never auto-link.
    queue.sort(key=lambda r:(not bool(r["candidates"]),r["signal_id"]))
    payload={"qualification":"INTERNAL_REVIEW_ONLY","registry_count":len(projects),"registry_coverage":coverage,"signal_count":len(queue),"existing_project_review_count":sum(bool(r["candidates"]) for r in queue),"unmatched_count":sum(not r["candidates"] for r in queue),"publication":False,"records":queue}
    save_json(root/"GTA_RADAR_CORPORATE_LIFECYCLE_REVIEW.json",payload)
    return {k:v for k,v in payload.items() if k!="records"}
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(run(args.results),indent=2))
