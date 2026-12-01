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
           "burlington", "vaughan", "kitchener", "ottawa", "kingston", "belleville",
           "cornwall", "woodstock", "ingersoll", "st thomas", "stratford", "sault ste marie",
           "thunder bay", "orillia", "bradford west gwillimbury", "innisfil", "clarington",
           "fort erie", "welland", "port colborne", "leamington", "tillsonburg", "quinte west")
def key(value):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).split())

def inspect(raw):
    try:
        decoded, encoding = raw.decode("utf-8-sig"), "utf-8-sig"
    except UnicodeDecodeError:
        # Observed non-UTF8 byte A0 in the official export. Strict Windows-1252
        # fallback for structural counts only; not a publisher-confirmed encoding.
        decoded, encoding = raw.decode("cp1252"), "cp1252_unconfirmed"
    reader = csv.reader(io.StringIO(decoded, newline=""), strict=True)
    headers = next(reader, [])
    normalized = [key(h) for h in headers]
    frequencies = Counter(normalized)
    required = {"case number", "case type", "municipality", "received date", "decision date", "municipal address"}
    missing = sorted(required - set(normalized))
    ambiguous = sorted(k for k in required if frequencies[k] > 1)
    if missing or ambiguous:
        raise ValueError("Provincial CSV schema requires review: missing="+repr(missing)
                         +"; ambiguous="+repr(ambiguous)+"; headers="+repr(normalized[:100]))
    # Ignore duplicate non-required columns rather than overwrite them in DictReader.
    positions = {k: normalized.index(k) for k in required}
    hits, dated, total = Counter(), Counter(), 0
    for row in reader:
        if not row or not any(v.strip() for v in row):
            continue
        if len(row) != len(headers):
            raise ValueError("Malformed provincial CSV row width")
        total += 1
        municipality = key(row[positions["municipality"]])
        for target in TARGETS:
            if municipality == target or municipality in ("city of "+target, "municipality of "+target, target+" city"):
                hits[target] += 1
                if row[positions["received date"]].strip():
                    dated[target] += 1
    return dict(status="SCHEMA_OBSERVED", encoding=encoding, rows=total, headers=normalized,
                ignored_duplicate_headers=sorted(k for k,n in frequencies.items() if n>1 and k not in required),
                target_municipality_exact_label_counts={t:hits[t] for t in TARGETS},
                target_received_date_populated={t:dated[t] for t in TARGETS},
                source=CATALOGUE, scope="Ministry approval authority only",
                publication=False, project_records_retained=0,
                source_class="HISTORICAL_ONLY", catalogue_date_range_end="2015-07-12",
                catalogue_last_updated="2016-02-23", eligible_for_current_feed=False)

def probe():
    check_robots(HOST, (URL,))
    return inspect(read_response(URL, max_bytes=32_000_000))

if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
