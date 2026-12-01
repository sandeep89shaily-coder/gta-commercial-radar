"""Alberta CSV source diagnostics: report schemas and counts, never export source records."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path

from gta_alberta_municipal_pilot import check_robots, read_response, save_json

SOURCES = (
    ("lethbridge_development", "https://gis.lethbridge.ca",
     "https://gis.lethbridge.ca/OpenData/DataSets/DevelopmentPermits.csv"),
    ("lethbridge_building", "https://gis.lethbridge.ca",
     "https://gis.lethbridge.ca/OpenData/DataSets/BuildingPermits.csv"),
    ("alberta_major_projects", "https://open.alberta.ca",
     "https://open.alberta.ca/dataset/3e4efd44-7a00-46d1-9c7c-171028a01066/resource/b69a4239-06fb-4e02-b011-7de59ced8fa3/download/majorprojects.csv"),
)


def inspect_csv(raw):
    # Do not retain row values, applicant names or personal contact details.
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, None)
    if not header or len(header) < 2 or len(header) > 200 or any(not c.strip() for c in header):
        raise ValueError("invalid CSV header")
    if len(set(c.strip().casefold() for c in header)) != len(header):
        raise ValueError("duplicate header")
    if any("<" in c or ">" in c for c in header):
        raise ValueError("unexpected markup")
    nonempty = [0] * len(header)
    count = 0
    for row in reader:
        if not row or not any(v.strip() for v in row):
            continue
        if len(row) != len(header):
            raise ValueError("inconsistent row width")
        count += 1
        for i, value in enumerate(row):
            nonempty[i] += bool(value.strip())
    return dict(columns=[dict(name=k, populated=n) for k, n in zip(header, nonempty)],
                rows=count, sha256=hashlib.sha256(raw).hexdigest(),
                download_bytes=len(raw), schema_status="OBSERVED_NOT_MAPPED")


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for key, host, url in SOURCES:
        try:
            check_robots(host, (url,))
            report = inspect_csv(read_response(url, max_bytes=32_000_000))
            results.append(dict(source=key, url=url, status="SCHEMA_OBSERVED", **report))
        except Exception as error:
            results.append(dict(source=key, url=url, status="FAILED", error=str(error)))
    save_json(output / "ALBERTA_CSV_SCHEMA_DIAGNOSTIC.json",
              dict(observed_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                   results=results, records_exported=0, publication=False))
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    results = run(args.output)
    print(json.dumps(results, indent=2))
    return 0 if all(r["status"] == "SCHEMA_OBSERVED" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
