"""Local-only CanadaBuys research import. Operator provenance is not independent verification."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
from gta_public_procurement import CANADA_BASE, CANADA_NEW, CANADA_OPEN, MAX_DOWNLOAD
from gta_western_procurement_pilot import pilot

def filenames(day):
    year=day.year if day.month>=4 else day.year-1
    return [CANADA_NEW,CANADA_OPEN]+[f"{y}-{y+1}-awardNotice-avisAttribution.csv"
            for y in range(year-(day.month==4 and day.day<=4),year+1)]

def attest_downloads(source, today=None):
    today=today or dt.date.today()
    source=Path(source)
    entries={}
    for filename in filenames(today):
        path=source/filename
        if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=MAX_DOWNLOAD:
            raise ValueError("Missing or excessive official download: "+filename)
        entries[filename]={"source_url":CANADA_BASE+filename,
                           "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest=dict(download_method="OPERATOR_OFFICIAL_DOWNLOAD",download_date=today.isoformat(),files=entries)
    (source/"canadabuys_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    return manifest

def local_import(source, output, today=None):
    today=today or dt.date.today()
    source=Path(source).resolve()
    output=Path(output).resolve()
    if source==output or source in output.parents or output in source.parents:
        raise ValueError("Input and output directories must be separate")
    manifest=json.loads((source/"canadabuys_manifest.json").read_text(encoding="utf-8"))
    expected=filenames(today)
    if manifest.get("download_method")!="OPERATOR_OFFICIAL_DOWNLOAD" or manifest.get("download_date")!=today.isoformat():
        raise ValueError("Same-day official manual download attestation required")
    entries=manifest.get("files")
    if not isinstance(entries,dict) or set(entries)!=set(expected):
        raise ValueError("Required official resource set differs")
    bodies={}
    for filename in expected:
        entry=entries[filename]
        path=source/filename
        if not isinstance(entry,dict) or entry.get("source_url")!=CANADA_BASE+filename:
            raise ValueError("Official resource URL mismatch")
        if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=MAX_DOWNLOAD:
            raise ValueError("Missing or excessive source file: "+filename)
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=entry.get("sha256"):
            raise ValueError("Source checksum mismatch: "+filename)
        bodies[CANADA_BASE+filename]=raw
    def reader(url,limit=MAX_DOWNLOAD):
        if url not in bodies or len(bodies[url])>limit:
            raise ValueError("Unexpected local resource")
        return bodies[url]
    result=pilot(output/"LOCAL_IMPORT",today=today,download=reader)
    result.update(access_mode="LOCAL_OPERATOR_SUPPLIED_NO_NETWORK",
                  snapshot_provenance="OPERATOR_ATTESTED_NOT_INDEPENDENTLY_VERIFIED",
                  operator_download_date=today.isoformat(),publication_approved=False)
    target=output/"LOCAL_IMPORT"/"WESTERN_FEDERAL_PROCUREMENT"
    (target/"WESTERN_PROCUREMENT_STATUS.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    (target/"SOURCE_PROVENANCE.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--attest-official-download",action="store_true",help="Use only if you manually downloaded all official files today")
    args=p.parse_args()
    if args.attest_official_download:
        attest_downloads(args.input)
    result=local_import(args.input,args.output)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["status"]=="COLLECTED" else 1)
