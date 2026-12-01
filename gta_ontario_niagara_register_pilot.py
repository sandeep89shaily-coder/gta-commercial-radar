"""Authorized offline Fort Erie and Port Colborne register parser."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, urljoin

SOURCES={"Fort Erie":"https://www2.forterie.ca/resource/planningApplications.xsp",
"Port Colborne":"https://www.portcolborne.ca/planning-building-infrastructure/planning-development/current-applications"}
FORT=re.compile(r"^(\w{3} \d{1,2}, \d{4}) (Official Plan Amendment|Zoning Amendment|Subdivision|Site Plan|Consent) - (.+)$")
PORT=re.compile(r"^(.+?)\s+-\s+(?:File No\.\s+)?((?:D\d{2}-\d{2}-\d{2})(?:\s*/\s*D\d{2}-\d{2}-\d{2})*)$",re.I)

def fort_detail(value):
    u=urlsplit(urljoin(SOURCES["Fort Erie"],value))
    params=parse_qs(u.query)
    if (u.scheme=="https" and u.netloc=="www2.forterie.ca" and
        u.path=="/resource/eservicesPlanning.xsp" and not u.fragment and
        set(params)=={"s1"} and len(params["s1"])==1 and
        re.fullmatch(r"[A-Z0-9-]{8,60}",params["s1"][0])):
        return u.geturl()
    return ""

def parse(city,text,today):
    if city not in SOURCES or len(text)>2_000_000:
        raise ValueError("Invalid source or oversized snapshot")
    rows={}
    conflicts=set()
    for line in text.splitlines():
        line=re.sub(r"^#{1,6}\s+","",line.strip())
        line=" ".join(line.split())
        detail=""
        if city=="Fort Erie":
            # Authorized markdown rendering retains the real application link.
            linked=re.fullmatch(r"(\w{3} \d{1,2}, \d{4}) \[([^\]]+)\]\(([^\s)]+)\)",line)
            if linked:
                detail=fort_detail(linked[3])
                line=linked[1]+" "+linked[2]
            m=FORT.fullmatch(line)
            if not m:
                continue
            try:
                date=dt.datetime.strptime(m[1],"%b %d, %Y").date()
            except ValueError:
                continue
            if date>today:
                continue
            address=m[3]
            key=(date.isoformat(),m[2],address.casefold())
            row=dict(address=address,category=m[2],application_ids=[],source_event_date=date.isoformat(),
                     date_basis="INDEX_DATE_UNVERIFIED",identity_state="PROVISIONAL_INDEX_KEY")
        else:
            m=PORT.fullmatch(line)
            if not m:
                continue
            ids=tuple(sorted(set(re.findall(r"D\d{2}-\d{2}-\d{2}",m[2].upper()))))
            key=ids
            label=m[1]
            location=re.sub(r"\s*\([^()]+\)$","",label)
            address=location if re.match(r"^(?:\d+\s|VL\s)",location,re.I) else ""
            row=dict(address=address,project_or_location_label=label,application_ids=list(ids),source_event_date="",
                     date_basis="UNKNOWN",identity_state="EXACT_FILE_IDS")
        row.update(city=city,province="ON",source_url=detail or SOURCES[city],index_source_url=SOURCES[city],source_publication_date="",
                   commercial_candidate=False,procurement_state="UNVERIFIED",publication=False)
        if key in rows and rows[key]!=row:
            old=rows[key]
            if city=="Fort Erie" and all(old[k]==v for k,v in row.items() if k!="source_url") and (old["source_url"]==SOURCES[city] or row["source_url"]==SOURCES[city]):
                row=row if detail else old
            else:
                conflicts.add(key)
        rows[key]=row
    counts={}
    for r in rows.values():
        for ident in r["application_ids"]:
            counts[ident]=counts.get(ident,0)+1
    return [r for k,r in sorted(rows.items()) if k not in conflicts and all(counts[x]==1 for x in r["application_ids"])]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("city",choices=SOURCES)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--authorized",action="store_true")
    a=p.parse_args()
    if not a.authorized:
        p.error("Authorized local snapshot required")
    from zoneinfo import ZoneInfo
    print(json.dumps(dict(records=parse(a.city,a.snapshot.read_text(encoding="utf-8"),dt.datetime.now(ZoneInfo("America/Toronto")).date()),live_collection=False,publication=False),indent=2))
if __name__=="__main__":
    main()
