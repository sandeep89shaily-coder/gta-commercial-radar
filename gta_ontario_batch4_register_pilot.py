"""Offline authorized planning register parsing for Innisfil and Clarington.
Input must be individual project text for Clarington, or structured register text
for Innisfil. No automated network requests or publication.
"""
import re
import json
import argparse
from pathlib import Path
SOURCES={
"Innisfil":"https://www.getinvolvedinnisfil.ca/planning",
"Clarington":"https://www.clarington.net/planning-and-development/land-development-and-building/current-development-proposals/"}
INN=re.compile(r"\b(?:D\d{2}|CPP|SL)-\d{4}-\d{3,4}\b",re.I)
CLA=re.compile(r"\b(?:ZBA|OPA)\s*\d{4}-\d{4}\b|\bS-C-\d{4}-\d{4}\b",re.I)
def parse(city,text):
    if city not in SOURCES or len(text)>2_000_000:
        raise ValueError("Invalid city or oversized snapshot")
    lines=[" ".join(x.split()) for x in text.splitlines() if x.strip()]
    records={}
    conflicts=set()
    def add(ids,address="",category=""):
        ids=tuple(sorted(set(x.upper().replace(" ","") for x in ids)))
        if not ids:
            return
        row=dict(city=city,province="ON",application_ids=list(ids),address=address,
                 category=category,source_url=SOURCES[city],source_publication_date="",
                 commercial_candidate=False,procurement_state="UNVERIFIED",publication=False)
        if ids in records and records[ids]!=row:
            conflicts.add(ids)
        records[ids]=row
    if city=="Innisfil":
        for i,line in enumerate(lines):
            if not re.match(r"^File Numbers?\s*\|",line,re.I):
                continue
            if i+1>=len(lines) or not lines[i+1].startswith("Municipal Address |"):
                continue
            address=lines[i+1].partition("|")[2].strip()
            category=lines[i-1].partition("|")[2].strip() if i and lines[i-1].startswith("Application Type |") else ""
            if address:
                add(INN.findall(line.partition("|")[2]),address,category)
    else:
        starts=[i for i,x in enumerate(lines) if re.fullmatch(r"(?:#{1,6}\s*)?File numbers?",x,re.I)]
        if len(starts)!=1:
            raise ValueError("Expected one project-specific file number section")
        block=[]
        for line in lines[starts[0]+1:starts[0]+12]:
            if re.match(r"^(?:#|Contact\b)",line,re.I):
                break
            block.append(line)
        add(CLA.findall(" ".join(block)))
    frequency={}
    for ids in records:
        for ident in ids:
            frequency[ident]=frequency.get(ident,0)+1
    return [v for ids,v in sorted(records.items()) if ids not in conflicts and all(frequency[x]==1 for x in ids)]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("city",choices=SOURCES)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--authorized",action="store_true")
    a=p.parse_args()
    if not a.authorized:
        p.error("Authorized snapshot required")
    rows=parse(a.city,a.snapshot.read_text(encoding="utf-8"))
    print(json.dumps(dict(records=rows,live_collection=False,publication=False),indent=2))
if __name__=="__main__":
    main()
