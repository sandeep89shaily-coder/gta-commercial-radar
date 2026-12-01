"""Licensed Ontario Builds community infrastructure reference, not municipal planning coverage."""
import argparse
import csv
import datetime as dt
import io
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from gta_alberta_municipal_pilot import check_robots, read_response, save_json

BASE="https://data.ontario.ca"
PACKAGE="aefd72d3-f67c-44ed-b017-b74e7ecd9258"
RESOURCE="36f92c5b-0c8b-4a4b-b4c5-d15a43894297"
API=BASE+"/api/3/action/package_show"
CATALOGUE=BASE+"/en/dataset/ontario-builds-key-infrastructure-projects/resource/"+RESOURCE
LICENCE="https://www.ontario.ca/page/open-government-licence-ontario"
CITIES=("Kingston","Belleville","Thunder Bay","Bradford West Gwillimbury","Woodstock",
        "Ingersoll","Tillsonburg","Orillia","Innisfil","Fort Erie","Port Colborne",
        "Cornwall","St. Thomas","Stratford","Sault Ste. Marie","Leamington","Quinte West")
FIELDS=("Community","Project","Category","Status","Address","Description",
        "Target Completion Date","Estimated Total Budget ($)","Supporting Ministry","Area")
def key(s):
    return " ".join(str(s or "").casefold().replace(".","").split())
def parse(raw,source_url):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames) or len(set(reader.fieldnames))!=len(reader.fieldnames):
        raise ValueError("Unexpected Ontario Builds schema")
    cities={key(c):c for c in CITIES}
    rows=[]; seen=set(); count=0
    for item in reader:
        count+=1
        if None in item or any(item.get(k) is None for k in FIELDS):
            raise ValueError("Malformed infrastructure record")
        city=cities.get(key(item["Community"]))
        if not city or not item["Project"].strip():
            continue
        # Area is the beneficiary, not necessarily the physical site.
        fields={k:item[k].strip() for k in FIELDS}
        ident=tuple(fields.values())
        if ident in seen:
            continue
        seen.add(ident)
        rows.append(dict(city=city,project=fields["Project"],category=fields["Category"],
          address=fields["Address"],scope=fields["Description"],source_status=fields["Status"],
          estimated_budget_as_published=fields["Estimated Total Budget ($)"],
          supporting_ministry=fields["Supporting Ministry"],beneficiary_area=fields["Area"],
          target_completion_date=fields["Target Completion Date"],source_publication_date="",
          source_url=source_url,catalogue_url=CATALOGUE,licence_url=LICENCE,
          attribution="Contains information licensed under the Open Government Licence – Ontario.",
          identity_state="PROJECT_REFERENCE_NOT_APPLICATION_ID",procurement_state="UNVERIFIED",
          publication=False))
    if not count:
        raise ValueError("Empty infrastructure dataset")
    return count,rows
def validate_source_url(url):
    parsed=urlsplit(url)
    prefix="/dataset/"+PACKAGE+"/resource/"+RESOURCE+"/download/"
    if parsed.scheme!="https" or parsed.netloc!="data.ontario.ca" or not parsed.path.startswith(prefix) or parsed.query or parsed.fragment or not re.fullmatch(r"ontbuilds-communities-20\d{6}\.csv",parsed.path[len(prefix):]):
        raise ValueError("Unrecognized official CSV URL")


def fetch(download=read_response,robots=check_robots):
    robots(BASE,(API,))
    result=json.loads(download(API,params={"id":PACKAGE}))
    package=result.get("result",{})
    if not result.get("success") or package.get("id")!=PACKAGE or package.get("license_id")!="OGL-ON-1.0":
        raise ValueError("Dataset identity or licence mismatch")
    matches=[r for r in package.get("resources",[]) if r.get("id")==RESOURCE]
    if len(matches)!=1:
        raise ValueError("Missing pinned English Communities resource")
    resource=matches[0]
    url=resource.get("url","")
    validate_source_url(url)
    robots(BASE,(url,))
    return (*parse(download(url,max_bytes=4_000_000),url),resource.get("last_modified",""))
def import_snapshot(manifest, output, today=None):
    """Operator-attested, licensed download; no network and no live coverage."""
    today=today or dt.datetime.now(ZoneInfo("America/Toronto")).date()
    manifest=Path(manifest)
    if manifest.stat().st_size>16000:
        raise ValueError("Oversized snapshot manifest")
    meta=json.loads(manifest.read_text(encoding="utf-8"))
    if (not isinstance(meta,dict) or meta.get("authorized") is not True or
        meta.get("licence_url")!=LICENCE or not str(meta.get("rights_evidence","")).strip()):
        raise ValueError("Explicit licensed snapshot evidence required")
    url=meta["source_url"]
    validate_source_url(url)
    acquired=dt.date.fromisoformat(meta["download_date"])
    version=dt.datetime.strptime(url.rsplit("-",1)[-1][:-4],"%Y%m%d").date()
    if not version<=acquired<=today:
        raise ValueError("Inconsistent snapshot version or acquisition date")
    root=manifest.parent.resolve()
    path=(root/meta["snapshot"]).resolve()
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size>4_000_000:
        raise ValueError("Invalid snapshot path or size")
    raw=path.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if meta.get("sha256")!=digest:
        raise ValueError("Snapshot SHA-256 mismatch")
    total,rows=parse(raw,url)
    counts=Counter(r["city"] for r in rows)
    for row in rows:
        row.update(input_provenance="AUTHORIZED_LOCAL_SNAPSHOT",snapshot_sha256=digest,
                   snapshot_download_date=str(acquired),snapshot_version_date=str(version))
    report=dict(status="AUTHORIZED_SNAPSHOT_REFERENCE_ONLY",source_rows=total,
                reference_rows=len(rows),city_counts={c:counts[c] for c in CITIES},
                source_url=url,licence_url=LICENCE,rights_evidence=str(meta["rights_evidence"])[:1000],
                snapshot_sha256=digest,snapshot_download_date=str(acquired),snapshot_version_date=str(version),
                current_snapshot=False,municipal_live_coverage=False,publication=False)
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    save_json(output/"PROJECT_REFERENCE_ONLY.json",rows)
    save_json(output/"STATUS.json",report)
    return report

def run(output,today=None,fetcher=fetch):
    today=today or dt.datetime.now(ZoneInfo("America/Toronto")).date()
    output.mkdir(parents=True,exist_ok=True)
    status_path=output/"STATUS.json"
    try:
        previous=json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError,ValueError):
        previous={}
    # At most one monthly attempt, including failures; never retry an HTTP denial.
    if previous.get("attempt_month")==today.strftime("%Y-%m"):
        return dict(previous,current_snapshot=False,status="MONTHLY_ATTEMPT_ALREADY_RECORDED")
    report=dict(attempt_month=today.strftime("%Y-%m"),attempt_date=str(today),publication=False,
                municipal_live_coverage=False,current_snapshot=False)
    try:
        total,rows,modified=fetcher()
        save_json(output/"PROJECT_REFERENCE_ONLY.json",rows)
        counts=Counter(r["city"] for r in rows)
        report.update(status="COLLECTED_REFERENCE_ONLY",source_rows=total,reference_rows=len(rows),
                      city_counts={c:counts[c] for c in CITIES},resource_modified=modified,current_snapshot=True)
    except Exception as exc:
        report.update(status="FAILED_OR_HELD",error=str(exc)[:200],previous_snapshot_preserved=True)
    save_json(status_path,report)
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--snapshot-manifest",type=Path,help="Import an operator-attested licensed local CSV, without network access")
    a=p.parse_args()
    result=import_snapshot(a.snapshot_manifest,a.output/"AUTHORIZED_SNAPSHOT") if a.snapshot_manifest else run(a.output)
    print(json.dumps(result,indent=2))
