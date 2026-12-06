"""Merge newly approved records with retained approved inventory; never publish automatically."""
import argparse
import json
import tempfile
from pathlib import Path
from validate_public_feed import validate_publication

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--previous", type=Path, required=True)
    p.add_argument("--incoming", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--remove-id", action="append", default=[])
    args = p.parse_args()
    previous = json.loads(args.previous.read_text(encoding="utf-8"))
    incoming = json.loads(args.incoming.read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in previous["records"]}
    rows.update({r["id"]: r for r in incoming["records"]})
    for record_id in args.remove_id:
        rows.pop(record_id, None)
    result = {**incoming, "minimum_records": 50, "records": sorted(rows.values(), key=lambda r: r["source_date"], reverse=True)}
    with tempfile.TemporaryDirectory() as directory:
        candidate = Path(directory) / "opportunities.json"
        candidate.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        validate_publication(candidate)
        args.out.write_bytes(candidate.read_bytes())

if __name__ == "__main__":
    main()
