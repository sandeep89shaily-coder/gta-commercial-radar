"""Check provincial planning approval records, not complete municipal coverage."""
import csv
import io
import json
import re
from collections import Counter
from gta_alberta_municipal_pilot import check_robots, read_response

HOST = "https://files.ontario.ca"
URL = HOST + "/opendata/municipal_land_use_planning_open_data.csv"
CATALOGUE = "https://data.ontario.ca/en/dataset/municipal-land-use-planning"
TARGETS = ("london", "sarnia", "chatham kent", "windsor", "mississauga", "st catharines",
           "burlington", "vaughan", "kitchener")
def key(value):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).split())

def inspect(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    names = {key(k): k for k in reader.fieldnames or []}
    required = {"case number", "case type", "municipality", "received date", "decision date", "municipal address"}
    if not required.issubset(names):
        raise ValueError("Provincial CSV schema requires review: "+repr(sorted(names)))
    hits, dated, total = Counter(), Counter(), 0
    for row in reader:
        if None in row:
            raise ValueError("Malformed provincial CSV row")
        total += 1
        municipality = key(row[names["municipality"]])
        for target in TARGETS:
            if municipality == target or municipality in ("city of "+target, "municipality of "+target, target+" city"):
                hits[target] += 1
                if row[names["received date"]]:
                    dated[target] += 1
    return dict(status="SCHEMA_OBSERVED", rows=total, headers=sorted(names),
                target_municipality_exact_label_counts={t:hits[t] for t in TARGETS},
                target_received_date_populated={t:dated[t] for t in TARGETS},
                source=CATALOGUE, scope="Ministry approval authority only",
                publication=False, project_records_retained=0)

def probe():
    check_robots(HOST, (URL,))
    return inspect(read_response(URL, max_bytes=32_000_000))

if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
