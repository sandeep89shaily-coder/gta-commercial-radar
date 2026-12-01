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
def run(results, workspace):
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
    def lane(name,script,args=()):
        try:
            p=subprocess.run([sys.executable,str(ROOT/script),*map(str,args)],cwd=ROOT,
                             capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=360)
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
                elif c in ("Bradford West Gwillimbury","Thunder Bay"):
                    from gta_ontario_bradford_thunder_export_pilot import parse, THUNDER
                    mapping=json.loads(local(e["mapping"]).read_text(encoding="utf-8")) if "mapping" in e else THUNDER if c=="Thunder Bay" else None
                    if mapping is None: raise ValueError("mapping required")
                    rows=parse(c,p,mapping)["records"]
                elif c in ("Woodstock","Ingersoll","Tillsonburg"):
                    from gta_ontario_oxford_index_pilot import parse
                    rows=[r for r in parse(p.read_text(encoding="utf-8"),today)[0] if r["city"]==c]
                elif c=="Orillia":
                    from gta_ontario_orillia_register_pilot import parse
                    rows=parse(p.read_text(encoding="utf-8"))
                elif c in ("Innisfil","Clarington"):
                    from gta_ontario_batch4_register_pilot import parse
                    rows=parse(c,p.read_text(encoding="utf-8"))
                elif c in ("Fort Erie","Port Colborne"):
                    from gta_ontario_niagara_register_pilot import parse
                    rows=parse(c,p.read_text(encoding="utf-8"),today)
                elif GROUPS[c]=="notice":
                    from gta_ontario_seven_notice_pilot import parse
                    row=parse(c,e["url"],p.read_text(encoding="utf-8"),today)
                    rows=[row] if row else []
                else: raise ValueError("no authorized offline adapter")
                records.extend(rows)
                status[c]["records"]+=len(rows)
                status[c]["status"]="AUTHORIZED_SNAPSHOT_REVIEW_ONLY"
            except Exception as ex:
                errors.append({"entry":i,"error":str(ex)[:200]})
    unique={json.dumps(r,sort_keys=True):r for r in records}
    for c in status:
        status[c]["records"]=sum(r.get("city")==c for r in unique.values())
    write(out/"EXPANSION_RECORDS_REVIEW_ONLY.json",list(unique.values()))
    write(out/"EXPANSION_COVERAGE.json",list(status.values()))
    report=dict(status="PARTIAL_EXPANSION_RESEARCH_ONLY",as_of=str(today),
                configured_existing=31,configured_new=len(GROUPS),configured_total=51,
                new_live_verified=0,authorized_snapshot_rows=len(unique),
                verified_first_publications=0,verified_buyers=0,publication=False,
                lanes=lanes,coverage=list(status.values()),input_errors=errors)
    write(out/"EXPANSION_STATUS.json",report)
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--workspace",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.results,a.workspace),indent=2))
