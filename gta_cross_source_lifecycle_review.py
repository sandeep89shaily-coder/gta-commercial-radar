"""Unify current-run review evidence without assigning lifecycle IDs or publishing."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from gta_corporate_lifecycle_review import match_signal
ROOT=Path(__file__).resolve().parent
def normalize(source,row):
    if source=="SEC":
        return dict(row,source=source,source_date=row.get("filing_date"),date_basis="FILING_DATE")
    if source=="FEDERAL_NEWS":
        return dict(signal_id=row["signal_id"],source=source,source_url=row["source_url"],company="",evidence_excerpt=row["title"],location_mentioned=row.get("location_mentioned",""),source_date=row.get("publisher_reported_date"),date_basis="PUBLISHER_REPORTED")
    if source=="GRANTS":
        return dict(signal_id=row["signal_id"],source=source,source_url=row["source_url"],company=row["company"],evidence_excerpt=row.get("title","")+" "+row.get("description",""),location_mentioned=row.get("recipient_city",""),source_date=row.get("agreement_event_date"),date_basis="AGREEMENT_EVENT_NOT_PUBLICATION",reference_number=row.get("reference_number"),location_basis="RECIPIENT_ADDRESS_NOT_PROJECT_SITE")
    if source=="LOBBYING":
        return dict(signal_id="|".join([row["registration_id"],row["company"],row["event_date"],row["event_type"]]),source=source,source_url=row["source_url"],company=row["company"],evidence_excerpt="; ".join(row["topics"]),location_mentioned="",source_date=row["event_date"],date_basis="LOBBYING_EVENT",location_basis="UNKNOWN")
    p=row["project"]
    return dict(signal_id=row["official_project_id"],source=source,source_url=p.get("project_url") or row["source_url"],company=p.get("recipient",""),evidence_excerpt=p["name"],location_mentioned=p.get("municipality",""),source_date=None,date_basis="SNAPSHOT_OBSERVATION_NOT_PROJECT_EVENT",observation=row["observation"],fields_changed=row.get("fields_changed",{}))
def build(inputs,projects):
    if not projects or len({p["project_id"] for p in projects})!=len(projects):
        raise ValueError("Empty or duplicate lifecycle register")
    evidence={};groups={};unmatched=[];ambiguous=[]
    for source,row in inputs:
        n=normalize(source,row)
        key=hashlib.sha256((source+"|"+n["signal_id"]).encode()).hexdigest()[:24]
        # Dataset catalogue URLs are not project-specific identity evidence.
        match=dict(n)
        if source in {"GRANTS","LOBBYING","HICC_PROJECTS","IAAC_ASSESSMENTS"}:
            match["source_url"]=""
        candidate=match_signal(match,projects)["candidates"]
        item=dict(n,evidence_id=key,candidates=candidate,confirmed_project_id=None,
                  publication=False,open_supplier_package_verified=False)
        if key in evidence:
            if evidence[key]!=item:raise ValueError("Conflicting source evidence identity")
            continue
        evidence[key]=item
        if len(candidate)==1:
            pid=candidate[0]["project_id"]
            groups.setdefault(pid,[]).append(key)
        elif candidate:ambiguous.append(key)
        else:unmatched.append(key)
    review=[{"candidate_project_id":pid,"evidence_ids":sorted(ids),"source_count":len({evidence[k]["source"] for k in ids}),"qualification":"REVIEW_ONLY_NOT_CONFIRMED"} for pid,ids in groups.items()]
    review.sort(key=lambda g:(-g["source_count"],-len(g["evidence_ids"]),g["candidate_project_id"]))
    return {"project_review_groups":review,"ambiguous_evidence_ids":sorted(ambiguous),"unmatched_evidence_ids":sorted(unmatched),"evidence":list(evidence.values())}
def run(results,corporate_status,free_status,*,projects=None,coverage=None):
    root=Path(results).resolve()
    if root.is_relative_to(ROOT/"website"):raise ValueError("Private review only")
    inputs=[];health={}
    def read(source,path,eligible,field="records"):
        if not eligible:
            health[source]="NO_CURRENT_RUN_REVIEW";return
        try:
            rows=json.loads(path.read_text(encoding="utf-8"))[field]
            # Normalize each source atomically: invalid source does not leak partial evidence.
            for row in rows:normalize(source,row)
            inputs.extend((source,r) for r in rows)
            health[source]="REVIEW_FILE_READ"
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            health[source]="REVIEW_FILE_HELD"
    c=root/"CORPORATE_INTELLIGENCE_REVIEW"
    f=root/"FREE_CORPORATE_SOURCE_REVIEW"
    # SEC review is a persistent historical queue, not new daily signals.
    read("SEC",c/"GTA_RADAR_CORPORATE_LIFECYCLE_REVIEW.json",corporate_status.get("status") in {"REVIEW_READY","PARTIAL_REVIEW_READY"} and corporate_status.get("collection_performed_this_run") is True)
    sources=free_status.get("sources",{}) if free_status.get("status")=="REVIEW_LANES_EVALUATED" and not free_status.get("reused_same_day_status") else {}
    def ok(name,allowed):return sources.get(name,{}).get("status") in allowed
    read("FEDERAL_NEWS",f/"federal_news/GTA_RADAR_FEDERAL_NEWS_REVIEW.json",ok("federal_news",{"ALL_FEEDS_PARSED","PARTIAL_FEEDS_PARSED"}))
    read("GRANTS",f/"grants/GTA_RADAR_FEDERAL_GRANT_REVIEW.json",ok("federal_grants",{"REVIEW_READY","PARTIAL_CONFLICTS_HELD"}))
    read("LOBBYING",f/"lobbying/GTA_RADAR_LOBBYING_REVIEW.json",ok("lobbying",{"NORMALIZED_REVIEW_READY"}))
    for name in ("HICC_PROJECTS","IAAC_ASSESSMENTS"):
        read(name,f/"snapshots"/f"GTA_RADAR_{name}_CHANGES.json",sources.get(name,{}).get("changes_count") is not None,"changes")
    if not any(v=="REVIEW_FILE_READ" for v in health.values()):
        return {"status":"NO_CURRENT_SOURCE_REVIEW","source_health":health,"publication":False}
    if projects is None:
        from gta_lifecycle_public_review import load_projects
        projects,coverage=load_projects()
    payload=build(inputs,projects)
    summary={"status":"CROSS_SOURCE_REVIEW_READY","source_health":health,"registry_count":len(projects),"registry_coverage":coverage or "CALLER_SUPPLIED","evidence_count":len(payload["evidence"]),"project_group_count":len(payload["project_review_groups"]),"unmatched_count":len(payload["unmatched_evidence_ids"]),"ambiguous_count":len(payload["ambiguous_evidence_ids"]),"publication":False,"lifecycle_updates_applied":False,"source_freshness_verified":False}
    out=f/"GTA_RADAR_CROSS_SOURCE_LIFECYCLE_REVIEW.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix(".tmp")
    temp.write_text(json.dumps(dict(summary,**payload),indent=2,ensure_ascii=False),encoding="utf-8")
    temp.replace(out)
    return summary
