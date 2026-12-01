"""Offline Oxford County dated application index parser; no network or publication.
Input is an authorized plain-text rendering of the central application index,
not arbitrary PDF text. Index records are discovery signals, not qualified leads.
"""
import argparse
import datetime as dt
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

SOURCE = "https://www.oxfordcounty.ca/services-for-you/planning-and-development/development/applications/"
CITIES = {"Woodstock": "8", "Ingersoll": "6", "Tillsonburg": "7"}
ALL_CITIES = set(CITIES) | {"Norwich", "Zorra", "East Zorra-Tavistock", "South-West Oxford", "Blandford-Blenheim", "Blandford Blenheim"}
FILE = re.compile(r"(?<![A-Z0-9])(?:OP\s*\d{2}-\d+-\d+|ZN\s*\d+-\d{2}-\d+|(?:B|A|SB)\s*\d{2}-\d+-\d+)(?![\d-])", re.I)
POSTED = re.compile(r"Posted on (\d{2}/\d{2}/\d{4})", re.I)

DETAIL_PREFIX = "/services-for-you/planning-and-development/development/applications/detail/"
LINK = re.compile(r"^\[([^\]]+)\]\(([^\s)]+)\)$")

def detail_url(value):
    """Accept only explicit links to the official application detail namespace."""
    u=urlsplit(urljoin(SOURCE,value))
    if (u.scheme=="https" and u.netloc=="www.oxfordcounty.ca" and
        u.path.startswith(DETAIL_PREFIX) and
        re.fullmatch(r"[a-z0-9-]+/?",u.path[len(DETAIL_PREFIX):]) and
        not u.query and not u.fragment):
        return u.geturl()
    return ""

def parse(text, today):
    if len(text)>2_000_000:
        raise ValueError("Input too large")
    lines=[re.sub(r"^#{1,6}\s+","",s.strip()) for s in text.splitlines() if s.strip()]
    rows={}
    conflicts=set()
    rejected=0
    for i in range(2,len(lines)):
        m=POSTED.fullmatch(lines[i])
        if not m or lines[i-1] not in ALL_CITIES:
            continue
        city=lines[i-1]
        if city not in CITIES:
            continue
        heading=lines[i-2]
        detail=""
        link=LINK.fullmatch(heading)
        if link:
            heading=link.group(1)
            detail=detail_url(link.group(2))
        ids=tuple(sorted(set(re.sub(r"\s+","",v.upper()) for v in FILE.findall(heading))))
        try:
            date=dt.datetime.strptime(m.group(1),"%m/%d/%Y").date()
        except ValueError:
            rejected+=1
            continue
        def matches_city(ident):
            parts=ident.split("-")
            return (parts[0][2:] if ident.startswith("ZN") else parts[-1])==CITIES[city]
        if not ids or date>today or not all(matches_city(v) for v in ids):
            rejected+=1
            continue
        key=(city,ids)
        record=dict(city=city,province="ON",application_ids=list(ids),source_event_date=date.isoformat(),
            date_basis="INDEX_POSTED_DATE_NOT_FIRST_DISCLOSURE",source_url=detail or SOURCE,
            index_source_url=SOURCE,detail_url=detail,
            record_state="INDEX_ONLY_SCOPE_AND_ADDRESS_UNVERIFIED",commercial_candidate=False,
            procurement_state="UNVERIFIED",publication=False)
        if key in rows and rows[key]!=record:
            previous=rows[key]
            # Plain text and linked renderings of the same entry are equivalent.
            if previous["source_event_date"]==record["source_event_date"] and (not previous["detail_url"] or not detail):
                record=record if detail else previous
            else:
                conflicts.add(key)
        rows[key]=record
    records=[v for k,v in sorted(rows.items()) if k not in conflicts]
    # Hold intersecting ID groups as possible duplicates rather than inventing a merged project.
    owners={}
    overlap=set()
    for i,r in enumerate(records):
        for ident in r["application_ids"]:
            key=(r["city"],ident)
            if key in owners:
                overlap.update((owners[key],i))
            owners[key]=i
    return [r for i,r in enumerate(records) if i not in overlap],dict(
        rejected=rejected,conflicting_groups=len(conflicts),overlapping_groups=len(overlap),
        publication=False,live_collection=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--authorized",action="store_true",help="Confirm permitted local research use")
    a=p.parse_args()
    if not a.authorized:
        p.error("Authorized local snapshot required")
    from zoneinfo import ZoneInfo
    rows,status=parse(a.snapshot.read_text(encoding="utf-8"),dt.datetime.now(ZoneInfo("America/Toronto")).date())
    print(json.dumps(dict(status=status,records=rows),indent=2))
if __name__=="__main__":
    main()
