"""Package one manual Radar execution for dated review without altering source records.

No collection, database writes, paid AI, outreach, external requests or scheduling.
An archive of saved outputs is NOT validation of original official source facts.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import re
import zipfile
from pathlib import Path

EXTENSIONS={".csv",".json",".html",".pdf",".txt",".md"}
FOLDERS={
    "MONDAY_FULL_RADAR",
    "ONTARIO_EXPANSION_REVIEW",
    "LOCAL_QWEN_REVIEW",
    "COUNCIL_INTELLIGENCE_REVIEW",
    "INDUSTRIAL_PILOT",
    "COMMERCIAL_ACTIVATION_PILOT",
    "PRIORITY_3_4_ACCEPTANCE_PACK",
    "TORONTO_20_COMMERCIAL_REVIEW",
    "FACILITY_EVIDENCE_REVIEW",
    "TOTAL_INTELLIGENCE_REVIEW",
    # Bounded JSON/Markdown outputs of the new independently sourced
    # investment and company contact lane. No saved API tokens or SQLite.
    "GTA_RADAR_INVESTMENT_DISCOVERY",
    "GTA_RADAR_ANNOUNCEMENT_QUALIFICATION",
    "GTA_RADAR_CONTACT_INTELLIGENCE",
    "GTA_RADAR_INVESTMENT_CONTACT_BRIDGE",
    "COUNCIL_CAPTURED_PDF_BRIDGE",
    "PROJECT_DOCUMENT_RECONCILIATION",
    "FRESH_AI_INVESTIGATIONS",
    "PROJECT_LIFECYCLE_REVIEW",
    "CORPORATE_INTELLIGENCE_REVIEW",
    "FREE_CORPORATE_SOURCE_REVIEW",
}
MAX_FILE_BYTES=55_000_000
MAX_TOTAL_BYTES=250_000_000
SOURCE_PREFIX="GTA_RADAR_RESULTS/"
MANIFEST="RUN_ARCHIVE_MANIFEST.json"
REDACT=re.compile(r"(?:password|secret|credential|api[_-]?key|token|private[_-]?key|auth[_-]?cookie)",re.I)


def _source_files(results):
    root=Path(results).resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        try:
            rel=path.resolve().relative_to(root)
        except ValueError:
            continue
        parts=rel.parts
        if not parts or len(parts)>7 or path.suffix.lower() not in EXTENSIONS:
            continue
        if any(REDACT.search(part) for part in parts):
            continue
        if any(part.lower() in ("logs","cache","secrets",".git",".venv","venv")
               for part in parts):
            continue
        if len(parts)==1:
            if not (path.name.startswith("GTA_RADAR_") or
                    path.name in ("INSTALLED_COMMIT.json","GTA_RADAR_DISCOVERY_RUN_STATUS.json")):
                continue
        elif parts[0] not in FOLDERS:
            continue
        yield path,rel


# Export finite diagnostic codes rather than raw logs (which can contain secrets).
# Only current-run log files at exact known collector paths are considered.
_DIAGNOSTIC_LOGS = (
    "V6_LOGS/municipal_collector.log", "V6_LOGS/business_collector.log",
    "MONDAY_FULL_RADAR/LOGS/daily_radar.log",
    "MONDAY_FULL_RADAR/LOGS/council_agenda_intelligence.log",
    "MONDAY_FULL_RADAR/LOGS/industrial_fulltext_news.log",
    "MONDAY_FULL_RADAR/LOGS/official_industrial_announcements.log",
)
_DIAGNOSTIC_PATTERNS = {
    "SOURCE_IDENTITY_MISMATCH": "URL failed identity check",
    "REQUESTS_DEPENDENCY_WARNING": "RequestsDependencyWarning",
    "TORONTO_SCHEDULE_ALLOWLIST_HOLD": "SOURCE_CSV_OUTSIDE_OFFICIAL_ALLOWLIST",
    "GIS_ROBOTS_DENIED": "ARCGIS_ROBOTS_ROBOTS_ACCESS_DENIED",
    "MISSISSAUGA_AGENDA_ADAPTER_GAP": "NO_DIRECT_PDC_URLS_SOURCE_ADAPTER_GAP",
    "INDUSTRIAL_INDEX_FAILED": "INDEX_FAILED",
    "PYTHON_TRACEBACK": "Traceback (most recent call last)",
    "SOURCE_FETCH_FAILED": "!! FAILED:",
}

def desktop_log_diagnostics(results, started):
    root = Path(results).resolve()
    out = {}
    for name in _DIAGNOSTIC_LOGS:
        path = root / name
        if started is None or path.is_symlink() or not path.is_file():
            continue
        try:
            resolved = path.resolve()
            if not resolved.is_relative_to(root):
                continue
            info = resolved.stat()
            modified = dt.datetime.fromtimestamp(info.st_mtime, dt.timezone.utc)
            if modified < started:
                continue
            if info.st_size > 2_000_000:
                out[name] = {"status": "LOG_TOO_LARGE_HELD"}
                continue
            data = resolved.read_text(encoding="utf-8", errors="replace")
            out[name] = {"status": "CODE_SCAN_ONLY",
                         "modified_utc": modified.isoformat(),
                         "diagnostic_counts": {code: data.count(pattern) for code, pattern
                                               in _DIAGNOSTIC_PATTERNS.items() if pattern in data}}
        except OSError:
            out[name] = {"status": "LOG_UNREADABLE_HELD"}
    return out


def create(results, *, output=None, now=None):
    results=Path(results)
    if not results.is_dir():
        raise FileNotFoundError("MISSING_GTA_RADAR_RESULTS")
    report_file=results/"MONDAY_FULL_RADAR"/"MONDAY_FULL_RADAR_STATUS.json"
    if not report_file.is_file():
        raise ValueError("NO_FULL_INTEGRATED_RUN_MANIFEST")
    status=json.loads(report_file.read_text(encoding="utf-8"))
    if not isinstance(status,dict) or status.get("mode")!="MANUAL_COMPLETE_RADAR_REVIEW":
        raise ValueError("WRONG_RUN_MANIFEST_TYPE")
    instant=now or dt.datetime.now().astimezone()
    stamp=instant.strftime("%Y-%m-%d_%H%M%S")
    outdir=Path(output) if output else results.parent/"GTA_RADAR_EXPORTS"
    outdir.mkdir(parents=True,exist_ok=True)
    destination=outdir/("GTA_RADAR_RESULTS_"+stamp+".zip")
    if destination.exists():
        raise FileExistsError("ARCHIVE_ALREADY_EXISTS:"+str(destination))
    # Preserve retained evidence, but distinguish it from outputs written this run.
    # Modification time is only file provenance, never an event/publication date.
    try:
        started=dt.datetime.fromisoformat(str(status.get("started_utc","")).replace("Z","+00:00"))
        if started.tzinfo is None:
            started=None
    except ValueError:
        started=None
    def file_age(mtime_ns):
        if started is None:
            return "RUN_START_UNKNOWN"
        modified=dt.datetime.fromtimestamp(mtime_ns/1e9,dt.timezone.utc)
        return "WRITTEN_SINCE_RUN_START" if modified>=started else "RETAINED_PRE_RUN"
    collected=[]
    skipped=[]
    size=0
    for path,relative in _source_files(results):
        info=path.stat()
        file_size=info.st_size
        name=relative.as_posix()
        if file_size>MAX_FILE_BYTES or size+file_size>MAX_TOTAL_BYTES:
            skipped.append({"file":name,"reason":"SIZE_LIMIT"})
            continue
        collected.append((path,name,file_size,info.st_mtime_ns))
        size+=file_size
    if not collected:
        raise ValueError("NO_REVIEW_OUTPUTS_TO_ARCHIVE")
    execution_passed=(status.get("fresh_collection_verified")
                      and status.get("collection_performed")
                      and not status.get("failed_stages"))
    source_warnings=status.get("optional_source_warnings") or {}
    warning_only=bool(source_warnings.get("optional_failed_stages")
                      or source_warnings.get("blocked_sources")
                      or source_warnings.get("industrial_source_warnings")
                      or status.get("status")=="ALL_STAGES_RAN_WITH_SOURCE_WARNINGS_REVIEW_ONLY")
    mode=("FRESH_COLLECTION_EXECUTION_WITH_PARTIAL_SOURCES_NOT_VERIFIED"
          if execution_passed and warning_only
          else "FRESH_COLLECTION_EXECUTION_REPORTED_NOT_SOURCE_VERIFICATION"
          if execution_passed else
          "PARTIAL_OR_SAVED_EVIDENCE_ONLY_NOT_FRESH_VERIFIED")
    metadata={
        "archive_type":"GTA_RADAR_SOURCE_OUTPUTS_REVIEW_ONLY",
        "created_at":instant.isoformat(),
        "run_started_utc":status.get("started_utc",""),
        "integrated_run_status":status.get("status","UNKNOWN"),
        "freshness_gate":mode,
        "stage_failures":status.get("failed_stages",[]),
        "optional_source_warnings":source_warnings,
        "accepted_commercial_leads":0,
        "buyer_verified":False,
        "open_supplier_package_verified":False,
        "actual_business_openings_verified":False,
        "file_count":len(collected),
        "excluded_due_to_size":skipped,
        "file_inventory":[],
        "file_provenance_counts":{k:sum(file_age(x[3])==k for x in collected) for k in ("WRITTEN_SINCE_RUN_START","RETAINED_PRE_RUN","RUN_START_UNKNOWN")},
        "desktop_log_diagnostics": desktop_log_diagnostics(results, started),
        "desktop_run_summary":{
            "installed_commit":status.get("installed_commit",{}),
            "ontario_expansion":status.get("ontario_expansion",{}),
            "local_qwen":status.get("local_qwen",{}),
            "corporate_intelligence":status.get("corporate_intelligence",{}),
            "free_corporate_sources":status.get("free_corporate_sources",{}),
            "cross_source_lifecycle_review":status.get("cross_source_lifecycle_review",{}),
            "public_lifecycle_review":status.get("public_lifecycle_review",{}),
            "freshness_first_daily_selection":status.get("freshness_first_daily_selection",{}),
            "fresh_customer_release_gate":status.get("fresh_customer_release_gate",{}),
        },
        "note":"Source CSVs and hash continuity do not independently prove public posting dates or buyer/opening/procurement status. Keep original radar.sqlite and source files untouched.",
    }
    try:
        with zipfile.ZipFile(destination,"x",compression=zipfile.ZIP_DEFLATED,
                             compresslevel=5,allowZip64=True) as archive:
            for path,name,file_size,mtime_ns in collected:
                data=path.read_bytes()
                # Recheck size: fail closed on in-progress files, never publish
                # an inconsistent package as a completed manual execution.
                after=path.stat()
                if len(data)!=file_size or after.st_size!=file_size or after.st_mtime_ns!=mtime_ns:
                    raise ValueError("SOURCE_FILE_CHANGED_DURING_ARCHIVE:"+name)
                archive.writestr(SOURCE_PREFIX+name,data)
                metadata["file_inventory"].append({
                    "path":SOURCE_PREFIX+name,"bytes":len(data),
                    "sha256":hashlib.sha256(data).hexdigest(),
                    "modified_utc":dt.datetime.fromtimestamp(mtime_ns/1e9,dt.timezone.utc).isoformat(),
                    "run_file_provenance":file_age(mtime_ns)})
            archive.writestr(MANIFEST,json.dumps(metadata,indent=2))
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return {"archive":str(destination),"file_count":len(collected),
            "freshness_gate":mode,"source_bytes":size,
            "excluded_due_to_size":len(skipped),
            "file_provenance_counts":metadata["file_provenance_counts"],
            "buyer_verified":False,"actual_opening_verified":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,required=True)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    print(json.dumps(create(args.results,output=args.output),indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
