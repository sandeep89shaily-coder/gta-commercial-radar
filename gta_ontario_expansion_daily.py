"""Daily Ontario expansion research lanes. No automatic publication or Alberta collection."""
import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parent
GROUPS={
 "Ottawa":"GIS/export", "Kingston":"GIS", "Belleville":"GIS", "Thunder Bay":"export",
 "Bradford West Gwillimbury":"export", "Woodstock":"Oxford", "Ingersoll":"Oxford",
 "Tillsonburg":"Oxford", "Orillia":"register", "Innisfil":"register", "Clarington":"register",
 "Fort Erie":"register", "Port Colborne":"register", "Cornwall":"notice", "St. Thomas":"notice",
 "Stratford":"notice", "Sault Ste. Marie":"notice", "Welland":"notice", "Leamington":"notice",
 "Quinte West":"notice"}
def write(path,data):
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
        tmp=Path(f.name)
    tmp.replace(path)
def run(results, workspace, *, not_before=None):
    results=Path(results); workspace=Path(workspace)
    out=results/"ONTARIO_EXPANSION_REVIEW"
    out.mkdir(parents=True,exist_ok=True)
    today=dt.datetime.now(ZoneInfo("America/Toronto")).date()
    # Only explicitly attested local snapshots, not arbitrary files or downloads.
    root=workspace/"ONTARIO_AUTHORIZED_INPUTS"
    registry=root/"manifest.json"
    status={c:dict(city=c,source_type=t,status="AUTHORIZED_INPUT_REQUIRED",records=0,
                   live_collection=False,publication=False) for c,t in GROUPS.items()}
    records=[]; errors=[]; lanes={}
    def lane(name,script,args=(),timeout=360):
        try:
            p=subprocess.run([sys.executable,str(ROOT/script),*map(str,args)],cwd=ROOT,
                             capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
            data=json.loads(p.stdout)
            lanes[name]={"exit_code":p.returncode,"result":data}
            return data
        except Exception as e:
            lanes[name]={"status":"FAILED","error":str(e)[:200]}
            return {}
    meta=lane("GIS_schema","gta_ontario_operational_schema_check.py")
    tb=lane("GIS_metadata","gta_ontario_batch3_gis_diagnostic.py")
    for c in ("Ottawa","Kingston","Belleville","Thunder Bay"):
        status[c]["diagnostic"]=meta.get(c,tb.get(c,{}))
        status[c]["status"]="LIVE_RECORD_ACCESS_NOT_CONFIRMED"
    # Ottawa and Kingston have dataset-specific open licence evidence.
    # Belleville remains metadata-only pending explicit permission.
    status["Belleville"]["status"]="PERMISSION_REQUIRED_NONCOMMERCIAL_TERMS"
    status["Belleville"]["permission_contact"]="GIS@belleville.ca"
    status["Belleville"]["terms_url"]="https://www.belleville.ca/council-and-administration/city-policies/terms-of-use/"
    live_rows=[]
    with tempfile.TemporaryDirectory(prefix="ontario-gis-intake-") as tmp:
        live=lane("Ottawa_live","gta_ontario_ottawa_kingston_pilot.py",
                  ["--output",tmp,"--authorized-city","Ottawa","--authorized-city","Kingston","--authorized-city","Kingston permits","--authorized-city","Welland"])
        for source in ("Ottawa","Kingston","Kingston permits","Welland"):
            city="Kingston" if source=="Kingston permits" else source
            item=live.get(source,{})
            status[city].setdefault("live_source_results",{})[source]=item
            if source!="Kingston permits":
                status[city]["live_result"]=item
            try:
                if item.get("status")=="OK" and type(item.get("source_rows")) is int and item["source_rows"]>0:
                    rows=json.loads((Path(tmp)/(source.upper()+"_PLANNING_RESEARCH_ONLY.json")).read_text(encoding="utf-8"))
                    if not isinstance(rows,list) or any(not isinstance(r,dict) or r.get("city")!=city or r.get("publication") is not False for r in rows):
                        raise ValueError("Invalid GIS review output")
                    live_rows.extend(rows)
                    status[city].update(status="LIVE_RECORDS_RETRIEVED_REVIEW_ONLY",live_collection=True,
                        source_rows=status[city].get("source_rows",0)+item["source_rows"],
                        commercial_candidates=status[city].get("commercial_candidates",0)+item.get("commercial_candidates",0),
                        scope_verification_queue=status[city].get("scope_verification_queue",0)+item.get("scope_verification_queue",0))
                elif not status[city]["live_collection"]:
                    status[city]["status"]="LIVE_ATTEMPT_HELD_OR_EMPTY"
            except (OSError,ValueError,TypeError) as exc:
                errors.append({"city":city,"error":str(exc)[:200]})
                if not status[city]["live_collection"]:
                    status[city]["status"]="LIVE_OUTPUT_INVALID"
    write(out/"EXPANSION_LIVE_RECORDS_REVIEW_ONLY.json",live_rows)
    # Supplemental regional records are reference-only and never counted as full local coverage.
    regional=lane("Durham_planning_reference","gta_staged_durham_sources.py",
                  ["--output",out/"DURHAM_PLANNING_REFERENCE","--planning-only"])
    status["Clarington"]["regional_reference"]={
        "retained_rows":regional.get("clarington_regional_reference_rows",0),
        "current_snapshot_rows":regional.get("clarington_current_snapshot_rows",0),
        "source_statuses":regional.get("sources",[]),
        "complete_local_coverage":False,"publication":False}
    # Provincial infrastructure is supplementary reference evidence, not local application collection.
    infrastructure=lane("Ontario_infrastructure_reference","gta_ontario_infrastructure_reference.py",["--output",out/"ONTARIO_INFRASTRUCTURE_REFERENCE"])
    # Expose licensed provincial reference coverage per municipality, independently
    # of municipal GIS status. Monthly retained data is not a fresh retrieval.
    counts=infrastructure.get("city_counts",{})
    if not isinstance(counts,dict):
        counts={}
    for city,count in counts.items():
        if city not in status or type(count) is not int or count<0:
            continue
        current=(infrastructure.get("current_snapshot") is True and
                 infrastructure.get("status")=="COLLECTED_REFERENCE_ONLY")
        status[city]["provincial_infrastructure_reference"]={
            "retained_rows":count,
            "current_snapshot_rows":count if current else 0,
            "attempt_date":infrastructure.get("attempt_date",""),
            "source_status":infrastructure.get("status","UNKNOWN"),
            "complete_local_coverage":False,"publication":False}
    # Optional alternative document lane; source-specific permission manifest only.
    # Keep reference records separate from local application coverage and publication.
    alternative_manifest=root/"alternative_document_permissions.json"
    alternative_args=["--output",out/"ALTERNATIVE_DOCUMENTS"]
    if alternative_manifest.is_file():
        alternative_args.extend(["--approvals",alternative_manifest])
    alternative_documents=lane("alternative_documents","gta_ontario_alternative_documents.py",alternative_args)
    # Shared document-intelligence lane for the entire existing 31+20 roster.
    doc_args=["--output",out/"ALL_MUNICIPAL_DOCUMENTS"]
    for flag,filename in (("--permissions","municipal_document_permissions.json"),
                          ("--sources","municipal_document_additional_sources.json")):
        if (root/filename).is_file():
            doc_args.extend([flag,root/filename])
    all_documents=lane("all_municipal_documents","gta_ontario_municipal_document_collector.py",doc_args)
    document_enrichment={}
    if all_documents.get("configured_municipalities")==51 or not_before is not None:
        # Current captured PDFs are an independent source, even if the shared
        # document index collector crashed. The capture reuse gate remains.
        enrichment_args=list(doc_args)
        if not_before is not None:
            enrichment_args.extend(["--results",results,"--not-before",not_before])
        capture_permissions=root/"captured_pdf_reuse_permissions.json"
        if capture_permissions.is_file():
            enrichment_args.extend(["--capture-permissions",capture_permissions])
        document_enrichment=lane("municipal_document_enrichment","gta_ontario_document_enrichment.py",enrichment_args,timeout=900)

    media=lane("municipal_meeting_media","gta_ontario_meeting_media_daily.py",
               ["--workspace",root,"--output",out/"ALL_MUNICIPAL_MEDIA"],timeout=1800)

    # Licensed Ontario research pilots; separate outputs, never merged as fresh leads.
    lane("Windsor","gta_windsor_open_data_pilot.py",["--output",out])
    lane("London","gta_london_vacant_land_pilot.py",["--output",out])
    if registry.is_file():
        try:
            entries=json.loads(registry.read_text(encoding="utf-8"))
            if not isinstance(entries,list): raise ValueError("manifest must be a list")
            if len(entries)>100: raise ValueError("manifest exceeds 100 entries")
        except Exception as e:
            errors.append(str(e)[:200]); entries=[]
        def local(name):
            p=(root/name).resolve()
            if not p.is_relative_to(root.resolve()) or not p.is_file(): raise ValueError("invalid snapshot path")
            return p
        for i,e in enumerate(entries):
            try:
                c=e["city"]
                if c not in GROUPS or e.get("authorized") is not True or not str(e.get("rights_evidence","")).strip():
                    raise ValueError("explicit source-specific permission evidence required")
                p=local(e["snapshot"])
                if p.stat().st_size>20_000_000: raise ValueError("snapshot too large")
                if c=="Ottawa":
                    from gta_ontario_ottawa_open_export import parse
                    rows=parse(p,json.loads(local(e["mapping"]).read_text(encoding="utf-8")))["records"]
                elif c in ("Bradford West Gwillimbury","Thunder Bay","Kingston","Belleville") or (c in ("Quinte West","Woodstock","Ingersoll","Tillsonburg","Innisfil") and e.get("format")=="csv"):
                    from gta_ontario_bradford_thunder_export_pilot import parse, THUNDER
                    mapping=json.loads(local(e["mapping"]).read_text(encoding="utf-8")) if "mapping" in e else THUNDER if c=="Thunder Bay" else None
                    if mapping is None: raise ValueError("mapping required")
                    rows=parse(c,p,mapping,source_url=e.get("url"),today=today)["records"]
                elif c in ("Woodstock","Ingersoll","Tillsonburg"):
                    from gta_ontario_oxford_index_pilot import parse
                    rows=[r for r in parse(p.read_text(encoding="utf-8"),today)[0] if r["city"]==c]
                elif c=="Orillia":
                    from gta_ontario_orillia_register_pilot import parse
                    rows=parse(p.read_text(encoding="utf-8"))
                elif c in ("Innisfil","Clarington"):
                    from gta_ontario_batch4_register_pilot import parse
                    rows=parse(c,p.read_text(encoding="utf-8"),e.get("url"))
                elif c in ("Fort Erie","Port Colborne"):
                    from gta_ontario_niagara_register_pilot import parse
                    rows=parse(c,p.read_text(encoding="utf-8"),today)
                elif GROUPS[c]=="notice":
                    from gta_ontario_seven_notice_pilot import parse
                    row=parse(c,e["url"],p.read_text(encoding="utf-8"),today)
                    rows=[row] if row else []
                else: raise ValueError("no authorized offline adapter")
                for row in rows:
                    row["input_provenance"]="AUTHORIZED_LOCAL_SNAPSHOT"
                    row["rights_evidence"]=str(e["rights_evidence"]).strip()[:1000]
                records.extend(rows)
                status[c]["records"]+=len(rows)
                if not status[c]["live_collection"]:
                    status[c]["status"]="AUTHORIZED_SNAPSHOT_REVIEW_ONLY"
            except Exception as ex:
                errors.append({"entry":i,"error":str(ex)[:200]})
    unique={json.dumps(r,sort_keys=True):r for r in records}
    for c in status:
        status[c]["snapshot_records"]=sum(r.get("city")==c for r in unique.values())
        status[c]["live_review_records"]=sum(r.get("city")==c for r in live_rows)
        status[c]["records"]=status[c]["snapshot_records"]+status[c]["live_review_records"]
    write(out/"EXPANSION_RECORDS_REVIEW_ONLY.json",list(unique.values()))
    write(out/"EXPANSION_COVERAGE.json",list(status.values()))
    report=dict(status="PARTIAL_EXPANSION_RESEARCH_ONLY",as_of=str(today),
                configured_existing=31,configured_new=len(GROUPS),configured_total=51,
                new_live_verified=sum(v["live_collection"] for v in status.values()),
                live_review_rows=len(live_rows),authorized_snapshot_rows=len(unique),
                verified_first_publications=0,verified_buyers=0,publication=False,
                lanes=lanes,coverage=list(status.values()),input_errors=errors,
                infrastructure_reference=infrastructure,alternative_documents=alternative_documents,
                all_municipal_documents=all_documents,document_enrichment=document_enrichment,meeting_media=media)
    # Use the existing municipal request generator, not a second contact registry.
    try:
        from gta_ggh_source_access_recovery import run as access_requests
        request_status=access_requests(results,today=today,expansion_report=report,output=out/"ACCESS_REQUESTS")
        report["access_requests"]={k:request_status[k] for k in ("municipalities","ready_to_send_requests","web_request_routes","emails_sent")}
    except (OSError,ValueError,TypeError,KeyError) as exc:
        report["access_requests"]={"status":"REQUEST_PACKET_FAILED","error_type":type(exc).__name__}
    write(out/"EXPANSION_STATUS.json",report)
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.results,a.workspace),indent=2))
