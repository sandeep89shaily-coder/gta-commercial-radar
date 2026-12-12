"""Check the watchlist against public evidence already collected by Radar today."""

import csv
import json
import datetime as dt
import re
from urllib.parse import urlsplit

from gta_freshness import _date
from gta_utility_milestones import OUTPUT as UTILITY_MILESTONES

SOURCES = {
    "GTA_RADAR_UNIFIED_MUNICIPAL_DAILY_CHANGES.csv":
        ("source_record_date", "record_source_url", ("description", "company_name", "current_status")),
    "GTA_RADAR_FRESH_INDUSTRIAL_ANNOUNCEMENTS.csv":
        ("publisher_reported_date", "source_url", ("title", "industrial_scope_quote")),
    "GTA_RADAR_FULLTEXT_EQUIPMENT_FRESH_RESEARCH.csv":
        ("publisher_reported_date", "source_url", ("title", "scope_quote", "project_scope_quote",
                                                  "industrial_scope_quote", "equipment_excerpt")),
    "GTA_RADAR_EQUIPMENT_COMMERCIAL_INDEX.csv":
        ("source_date", "source_url", ("company", "equipment_or_scope", "municipality")),
    "GTA_RADAR_FEDDEV_ALL40_EVIDENCE.csv":
        ("article_reported_date","source_url",("headline","company_identified","equipment_evidence_quote","evidence_excerpt","city_mentioned_unverified")),
    "GTA_RADAR_PUBLIC_PROCUREMENT_COMMERCIAL_INVENTORY.csv":
        ("source_event_date","source_url",("title","scope","buyer","supplier","delivery_region","city","solicitation_id")),
    "GTA_RADAR_FRESH_GENERAL_RESEARCH_ALL.csv":
        ("source_event_date","source_url",("project_or_company","scope","company_source_claim","city","address_or_company_site_unverified")),
    "GTA_RADAR_FRESH_EQUIPMENT_RESEARCH_ALL.csv":
        ("source_event_date","source_url",("project_or_company","scope","company_source_claim","city")),
    UTILITY_MILESTONES:
        ("source_event_date", "source_url", ("company", "title", "scope", "location")),
}


def _normalize(text):
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def scan(root, projects, day, not_before):
    """Return source-dated name matches for human review and explicit coverage."""
    files = {}
    evidence = []
    for filename, (date_col, url_col, scope_cols) in SOURCES.items():
        path = root / filename
        if (not path.is_file() or path.is_symlink() or path.stat().st_mtime < not_before
                or path.stat().st_size > 20_000_000):
            continue
        files[filename] = 0
        with path.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if filename=="GTA_RADAR_FEDDEV_ALL40_EVIDENCE.csv" and row.get("article_retrieval_status")!="FETCHED":
                    continue
                if filename=="GTA_RADAR_PUBLIC_PROCUREMENT_COMMERCIAL_INVENTORY.csv" and (
                    row.get("observed_on")!=day.isoformat() or row.get("procurement_state")=="STALE_SNAPSHOT_RECHECK_REQUIRED"):
                    continue
                date = _date(row.get(date_col))
                url = (row.get(url_col) or "").strip()
                if not (date and day - dt.timedelta(days=4) <= date <= day):
                    continue
                try:
                    parsed = urlsplit(url)
                    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                        continue
                except ValueError:
                    continue
                scope = " ".join(row.get(field) or "" for field in scope_cols).strip()
                if not scope:
                    continue
                files[filename] += 1
                evidence.append((_normalize(scope), {
                    "source_url": url, "source_event_date": date.isoformat(),
                    "source_feed": filename, "source_excerpt": scope[:500],
                    "source_stage": row.get("procurement_state") or row.get("procurement_stage") or row.get("stage") or "",
                    "match_state":"POTENTIAL_NAME_MATCH_REVIEW_ONLY","publication":False,
                }))
    for filename in (
        "ONTARIO_EXPANSION_REVIEW/ALL_MUNICIPAL_DOCUMENTS/DOCUMENT_ENRICHMENT_REVIEW.json",
        "ONTARIO_EXPANSION_REVIEW/ALL_MUNICIPAL_MEDIA/MEETING_MEDIA_REVIEW.json",
    ):
        path=root/filename
        if (not path.is_file() or path.is_symlink() or path.stat().st_mtime<not_before
                or path.stat().st_size>20_000_000):
            continue
        try:
            report=json.loads(path.read_text(encoding="utf-8"))
            if report.get("status")!="REVIEW_ONLY" or report.get("publication") is not False:
                continue
            files[filename]=0
            for row in report.get("rows",[])[:24]:
                url=row.get("source_url","")
                p=urlsplit(url)
                if row.get("publication") is not False or p.scheme!="https" or not p.hostname or p.username or p.password:
                    continue
                scope=" ".join([str(row.get("city","")),str(row.get("title",""))]+
                               [str(e.get("text","")) for e in row.get("excerpts",[])[:12]])
                files[filename]+=1
                evidence.append((_normalize(scope),{"source_url":url,"source_event_date":"",
                    "source_feed":filename,"source_excerpt":scope[:500],
                    "date_status":"UNKNOWN_VERIFICATION_TASK_ONLY","publication":False}))
        except (OSError,ValueError,TypeError,AttributeError):
            continue
    # Expansion reviews have source-specific dates, not publication dates.
    # Reuse the existing audited source/date adapter rather than inventing dates
    # from the fresh output file mtime or parcel identity.
    try:
        from pathlib import Path
        from gta_comintel_local_ai import expansion_rows, EXPANSION_INPUT
        path=root/"ONTARIO_EXPANSION_REVIEW/EXPANSION_STATUS.json"
        if path.is_file() and not path.is_symlink() and path.stat().st_mtime>=not_before and path.stat().st_size<=20_000_000:
            status=json.loads(path.read_text(encoding="utf-8"))
            if status.get("as_of")==day.isoformat():
                since=dt.datetime.fromtimestamp(not_before).astimezone()
                rows,_=expansion_rows(root,day,status,since)
                files[EXPANSION_INPUT]=0
                for row in rows:
                    scope=" ".join(str(row.get(k,"")) for k in ("city","address_or_company_site_unverified","scope","category","stage"))
                    if not scope.strip():
                        continue
                    files[EXPANSION_INPUT]+=1
                    evidence.append((_normalize(scope),{"source_url":row["source_url"],"source_event_date":row["source_event_date"],
                        "source_feed":EXPANSION_INPUT,"source_excerpt":scope[:500],
                        "date_status":row["source_event_date_basis"],"match_state":"POTENTIAL_NAME_MATCH_REVIEW_ONLY","publication":False}))
    except (OSError,ValueError,TypeError,AttributeError,KeyError):
        pass
    results = {}
    for project in projects:
        names = {_normalize(project.get(field) or "") for field in ("name", "search_name")}
        names = {name for name in names if len(name) >= 4}
        locations = [_normalize(x) for x in re.split(r"/|;",project.get("location") or "") if _normalize(x)]
        # Multi-word project names can omit a location; short company names
        # require an explicitly mentioned site location. Do not merge projects.
        mentions = {}
        for text, record in evidence:
            padded = f" {text} "
            if any(f" {name} " in padded and
                   (" " in name or any(f" {location} " in padded for location in locations))
                   for name in names):
                # Preserve separate procurement stages/excerpts at the same
                # dataset URL, which may describe several distinct contracts.
                mentions[(record["source_url"], record["source_event_date"],record.get("source_stage",""),record["source_excerpt"])] = record
        results[project["project_id"]] = list(mentions.values())
    return files, results
