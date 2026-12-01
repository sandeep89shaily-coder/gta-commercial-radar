"""Authorized offline Orillia register text parser. No network or publication."""
import re
import json
import argparse
from pathlib import Path
SOURCE="https://www.orillia.ca/build-and-invest/planning-and-development/current-development-activity/"
FILE=re.compile(r"\bD\d{2}-\d+\b",re.I)
LABEL=re.compile(r"^Application Type\s*&\s*File (?:Number\(s\)|Numbers?|Nos?\.?)\s*:",re.I)
def parse(text):
    if len(text)>2_000_000:
        raise ValueError("snapshot too large")
    lines=[" ".join(l.split()) for l in text.splitlines() if l.strip()]
    rows={}
    conflicts=set()
    for i,line in enumerate(lines):
        if not LABEL.match(line):
            continue
        ids=tuple(sorted(set(x.upper() for x in FILE.findall(line))))
        if not ids:
            continue
        following=[]
        for candidate in lines[i+1:i+5]:
            if LABEL.match(candidate) or candidate.startswith("#"):
                break
            following.append(candidate)
        status=next((l.partition(":")[2].strip() for l in following if l.startswith("Status:")),"")
        if not status:
            continue
        row=dict(city="Orillia",province="ON",application_ids=list(ids),source_status=status,
                 source_url=SOURCE,source_publication_date="",record_state="INDEX_ONLY",
                 procurement_state="UNVERIFIED",commercial_candidate=False,publication=False)
        if ids in rows and rows[ids]!=row:
            conflicts.add(ids)
        rows[ids]=row
    counts={}
    for ids in rows:
        for ident in ids:
            counts[ident]=counts.get(ident,0)+1
    return [row for ids,row in sorted(rows.items()) if ids not in conflicts and all(counts[x]==1 for x in ids)]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--authorized",action="store_true")
    a=p.parse_args()
    if not a.authorized:
        p.error("authorized snapshot required")
    print(json.dumps({"records":parse(a.snapshot.read_text(encoding="utf-8")),"live_collection":False,"publication":False},indent=2))
if __name__=="__main__":
    main()
