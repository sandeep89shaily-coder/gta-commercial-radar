"""Seven Ontario municipal notice sources: authorized, single-notice offline intake.
No network, no publication. Identity is a verified notice URL or exact application
identifier, not a claim of unique project identity. Only labelled publication
dates count as notice dates; meeting/decision dates are never substituted.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

SOURCES={
 "Cornwall":("www.cornwall.ca","/en/news/posts/",r"\b(?:OPA|Z|A|B)-\d{1,3}-\d{2}\b"),
 "St. Thomas":("www.stthomas.ca","/business-development/planning-and-development/current-planning-applications/",r"\b(?:34-?T|34CDM)[- ]?\d{5}\b|\b[23]-\d{2}-\d{2}\b|\bSPC[- ]?\d{1,3}-\d{2}\b"),
 "Stratford":("www.stratford.ca","/live-here/building-and-planning-services/planning",r"\b(?:OPA|Z)\d{1,3}-\d{2}\b|\b31T\d{2}-\d{3}\b"),
 "Sault Ste. Marie":("saultstemarie.ca","/notice-",r"\bA-\d{1,3}-\d{2}-[A-Z]\b"),
 "Welland":("www.welland.ca","/news/posts/",r"\b(?:A|B|ZBA|OPA)-\d{1,4}-\d{2,4}\b"),
 "Leamington":("www.leamington.ca","/news/posts/",r"\bZBA\)?\s*#?\s*\d{1,5}\b"),
 "Quinte West":("quintewest.ca","/blog/",r"\bD(?:09|12)-[A-Z]\d{2}-\d{2}\b"),
}
PLANNING=re.compile(r"\b(zoning|official plan|minor variance|planning applications?|plan of subdivision|site plan|consent|development applications?)\b",re.I)
CLOSED=re.compile(r"\b(withdrawn|withdrawal|cancelled|canceled|refused|rejected)\b",re.I)
DATE=re.compile(r"^(?:Posted(?: on)?|Published(?: on)?):?\s+([A-Za-z]+ \d{1,2}, \d{4})$",re.I)
def parse(city,url,text,today):
    if city not in SOURCES or len(text)>500000:
        raise ValueError("Invalid municipality or oversized snapshot")
    host,prefix,pattern=SOURCES[city]
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!=host or not u.path.startswith(prefix) or u.query or u.fragment:
        raise ValueError("URL outside registered official source")
    # Registers are not individual notice pages; refuse to group entire registers.
    register=city in ("Stratford","St. Thomas")
    if register and len(text)>20000:
        raise ValueError("Provide a single separated register entry")
    lines=[re.sub(r"^#{1,6}\s+","",x.strip()) for x in text.splitlines() if x.strip()]
    if not lines:
        return None
    heading=lines[0]
    # Some municipal notices title the legal instrument rather than the application.
    # Require explicit planning content immediately beneath such notice headings.
    cornwall_passing=(city=="Cornwall" and re.match(r"^NOTICE OF THE PASSING OF BY-LAW\b",heading,re.I))
    sault_meeting=(city=="Sault Ste. Marie" and re.match(r"^Notice of Application and Public Meeting\b",heading,re.I))
    st_site_plan=(city=="St. Thomas" and re.match(r"^SPC[- ]?\d{1,3}-\d{2}\b",heading,re.I))
    if not PLANNING.search(heading) and not st_site_plan and not ((cornwall_passing or sault_meeting) and PLANNING.search(" ".join(lines[1:12]))):
        return None
    # Only heading identifiers (not neighbouring entries, legal references or body-wide numbers).
    ids=sorted(set(re.sub(r"\s+","",x.upper().replace(")","").replace("#","")) for x in re.findall(pattern,lines[0],re.I)))
    if st_site_plan:
        ids=sorted(set(re.sub(r"^SPC-?","SPC-",x) if x.startswith("SPC") else x for x in ids))
    if register and not ids:
        return None
    dates=set()
    for line in lines[1:8]:
        m=DATE.fullmatch(line)
        # Govstack and Quinte West show an unlabelled date in the article header.
        # Only use a standalone date before article prose, not arbitrary body dates.
        bare=re.fullmatch(r"(?:\*\s+)?([A-Za-z]+ \d{1,2}, \d{4})",line) if city in ("Cornwall","Welland","Leamington","Quinte West") and not register else None
        if m or bare:
            value=(m or bare)[1]
            for fmt in ("%B %d, %Y","%b %d, %Y"):
                try:
                    dates.add(dt.datetime.strptime(value,fmt).date())
                    break
                except ValueError:
                    pass
            else:
                raise ValueError("Invalid explicit publication date")
        elif len(line)>120 or re.match(r"^(?:TAKE NOTICE|NOTICE IS HEREBY|PLEASE TAKE NOTICE)",line,re.I):
            break
    if len(dates)>1 or any(d>today for d in dates):
        raise ValueError("Conflicting or future publication dates")
    state="HOLD_CLOSURE_REVIEW" if CLOSED.search(text) else "UNVERIFIED_SCOPE"
    key=city+"|"+url+"|"+("|".join(ids) if register else "")
    return dict(city=city,province="ON",notice_key=hashlib.sha256(key.encode()).hexdigest(),
        application_ids=ids,source_url=url,source_notice_date=next(iter(dates)).isoformat() if dates else "",
        source_publication_date="",date_basis="EXPLICIT_NOTICE_DATE_ONLY" if dates else "UNKNOWN",
        record_state=state,commercial_candidate=False,procurement_state="UNVERIFIED",publication=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("city",choices=SOURCES)
    p.add_argument("url")
    p.add_argument("snapshot",type=Path)
    p.add_argument("--authorized",action="store_true")
    a=p.parse_args()
    if not a.authorized:
        p.error("Authorized local snapshot required")
    from zoneinfo import ZoneInfo
    row=parse(a.city,a.url,a.snapshot.read_text(encoding="utf-8"),dt.datetime.now(ZoneInfo("America/Toronto")).date())
    print(json.dumps(dict(records=[row] if row else [],live_collection=False,publication=False),indent=2))
if __name__=="__main__":
    main()
