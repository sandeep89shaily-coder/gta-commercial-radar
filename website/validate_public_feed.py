"""Validate the curated five-day public website feed before GitHub Pages deployment.

A research-only CSV is never equivalent to operator-approved publication.
This module is deliberately read-only and never contacts external services.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent
DATA = SITE / "data" / "opportunities.json"
LANES = {"industrial_equipment", "commercial_development"}
MAX_BYTES = 4_000_000
MAX_RECORDS = 5000
# Exact legacy payload reviewed in the Nov. 23 audit. Any edit requires proof.
LEGACY_FEED_SHA256 = "25fcb9f789261b34f400b84b8f6e2b7f5d0e18e6344cbaeb707a5bd3a8ab9c4e"
EDITORIAL = SITE.parent / "editorial"
PROOF_FIELDS = ("source_url", "source_project_id", "address", "scope",
                "source_date", "date_basis", "stage", "buyer_verified",
                "open_supplier_package_verified")

TEXT_FIELDS = ("id", "title", "city", "scope", "source_project_id",
               "stage", "date_basis", "company", "address", "first_seen",
               "observation", "public_contact", "supplier_follow_up", "bid_deadline", "map_note",
               "project_value_basis", "construction_cost_basis", "project_area_basis",
               "building_area_basis", "design_capacity_basis", "equipment_quantity_summary",
               "procurement_value_status")
SAFE_KEYS = set(TEXT_FIELDS) | {
    "lane", "source_url", "source_date", "contact_source_url",
    "approved_for_publication", "rights_checked", "source_checked",
    "first_publication_verified", "buyer_verified",
    "open_supplier_package_verified", "map_latitude", "map_longitude",
    "map_precision", "map_note", "project_value_cad", "construction_cost_estimate_cad",
    "project_area_sqft_min", "building_area_sqm", "design_capacity_lpd",
    "dwelling_units", "commercial_area_sqm", "project_value_basis",
    "construction_cost_basis", "project_area_basis", "building_area_basis",
    "design_capacity_basis", "equipment_quantity_summary", "procurement_value_status"
}

def date(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("Date must have YYYY-MM-DD format")
    try:
        parsed = dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Invalid calendar date") from exc
    if parsed.isoformat() != value:
        raise ValueError("Date must have YYYY-MM-DD format")
    return parsed

def official_https(value):
    if not isinstance(value, str) or len(value) > 1600:
        return False
    try:
        u = urlsplit(value)
    except ValueError:
        return False
    return (u.scheme == "https" and bool(u.hostname)
            and not u.username and not u.password and not u.fragment
            and not any(c.isspace() for c in value))

def validate(path=DATA):
    path = Path(path)
    if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_BYTES:
        raise ValueError("MISSING_OR_UNSAFE_PUBLIC_FEED")
    obj = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(obj, dict) or obj.get("schema_version") != 1:
        raise ValueError("BAD_PUBLICATION_SCHEMA")
    if obj.get("window_days") != 5:
        raise ValueError("WINDOW_MUST_BE_FIVE_CALENDAR_DAYS")
    minimum = obj.get("minimum_records", 0)
    if type(minimum) is not int or minimum not in (0, 50):
        raise ValueError("INVALID_MINIMUM_RECORDS")
    entries = obj.get("records")
    if not isinstance(entries, list) or len(entries) > MAX_RECORDS:
        raise ValueError("INVALID_OR_OVERSIZED_PUBLIC_RECORDS")
    issued = obj.get("published_on") or ""
    if entries and not issued:
        raise ValueError("PUBLICATION_DATE_REQUIRED")
    day = date(issued) if issued else None
    seen = set()
    for i, row in enumerate(entries):
        if not isinstance(row, dict) or not set(row).issubset(SAFE_KEYS):
            raise ValueError(f"UNAPPROVED_PUBLIC_FIELDS:{i}")
        required = ("id", "lane", "title", "city", "scope", "source_url", "source_date")
        if not all(isinstance(row.get(k), str) and row.get(k).strip()
                   for k in required):
            raise ValueError(f"MISSING_SOURCE_OR_IDENTITY:{i}")
        if row["id"] in seen or len(row["id"]) > 420:
            raise ValueError(f"DUPLICATE_OR_OVERSIZED_ID:{i}")
        seen.add(row["id"])
        if row["lane"] not in LANES:
            raise ValueError(f"UNKNOWN_OPPORTUNITY_LANE:{i}")
        if any(not isinstance(row.get(k), str) or len(row[k]) > cap
               for k, cap in (("title", 180), ("city", 90),
                              ("scope", 1050))):
            raise ValueError(f"OVERSIZED_OR_INVALID_PUBLIC_TEXT:{i}")
        if not official_https(row["source_url"]):
            raise ValueError(f"UNSAFE_OR_MISSING_SOURCE_URL:{i}")
        if "public_contact" in row or "contact_source_url" in row:
            contact = row.get("public_contact")
            if not isinstance(contact, str) or not contact.strip() or not official_https(row.get("contact_source_url")):
                raise ValueError(f"PUBLIC_CONTACT_REQUIRES_SOURCE:{i}")
        numeric_metrics = ("project_value_cad", "construction_cost_estimate_cad",
                           "project_area_sqft_min", "building_area_sqm",
                           "design_capacity_lpd", "dwelling_units", "commercial_area_sqm")
        for metric in numeric_metrics:
            if metric in row and (not isinstance(row[metric], (int, float))
                                  or isinstance(row[metric], bool)
                                  or not math.isfinite(row[metric]) or row[metric] < 0):
                raise ValueError(f"INVALID_COMMERCIAL_METRIC:{i}:{metric}")
        for metric in ("project_value_basis", "construction_cost_basis", "project_area_basis",
                       "building_area_basis", "design_capacity_basis",
                       "equipment_quantity_summary", "procurement_value_status"):
            if metric in row and (not isinstance(row[metric], str) or not row[metric].strip()
                                  or len(row[metric]) > 1100):
                raise ValueError(f"INVALID_COMMERCIAL_METRIC_BASIS:{i}:{metric}")
        for value_key, basis_key in (("project_value_cad", "project_value_basis"),
                                     ("construction_cost_estimate_cad", "construction_cost_basis"),
                                     ("project_area_sqft_min", "project_area_basis"),
                                     ("building_area_sqm", "building_area_basis"),
                                     ("design_capacity_lpd", "design_capacity_basis")):
            if value_key in row and basis_key not in row:
                raise ValueError(f"COMMERCIAL_METRIC_BASIS_REQUIRED:{i}:{value_key}")
        has_map_lat = "map_latitude" in row
        has_map_lon = "map_longitude" in row
        if has_map_lat != has_map_lon:
            raise ValueError(f"INCOMPLETE_MAP_COORDINATES:{i}")
        if has_map_lat:
            lat, lon = row["map_latitude"], row["map_longitude"]
            if (not isinstance(lat, (int, float)) or isinstance(lat, bool)
                    or not math.isfinite(lat) or not 41 <= lat <= 57
                    or not isinstance(lon, (int, float)) or isinstance(lon, bool)
                    or not math.isfinite(lon) or not -96 <= lon <= -74):
                raise ValueError(f"INVALID_ONTARIO_MAP_COORDINATES:{i}")
            if row.get("map_precision") not in ("municipality", "address", "site_vicinity"):
                raise ValueError(f"UNSUPPORTED_MAP_PRECISION:{i}")
            note = row.get("map_note")
            if not isinstance(note, str) or not note.strip() or len(note) > 240:
                raise ValueError(f"MAP_LOCATION_LIMITATION_REQUIRED:{i}")
        elif any(k in row for k in ("map_precision", "map_note")):
            raise ValueError(f"MAP_METADATA_WITHOUT_COORDINATES:{i}")
        if any(row.get(flag) is not True for flag in (
                "approved_for_publication", "source_checked", "rights_checked")):
            raise ValueError(f"EXPLICIT_EDITORIAL_APPROVAL_REQUIRED:{i}")
        if any(row.get(flag) is not False for flag in (
                "first_publication_verified", "buyer_verified",
                "open_supplier_package_verified")):
            raise ValueError(f"UNSUPPORTED_VERIFICATION_CLAIM:{i}")
        source_day = date(row["source_date"])
        if day is None or source_day > day or (not minimum and (day - source_day).days > 4):
            raise ValueError(f"STALE_OR_FUTURE_SOURCE_DATE:{i}")
        for field in TEXT_FIELDS:
            value = row.get(field, "")
            if not isinstance(value, str) or len(value) > 1100:
                raise ValueError(f"INVALID_PUBLIC_TEXT:{i}:{field}")
    return {"records":len(entries), "published_on":issued,
            "window_days":5, "validated":True}

def select_public_rows(feed, today):
    """All recent records plus enough eligible older research to reach the floor."""
    def eligible(row):
        if date(row["source_date"]) > today:
            return False
        if re.match(r"^(?:cancelled|canceled|withdrawn|closed|completed|inactive)\b",
                    row.get("stage", ""), re.I):
            return False
        deadline = row.get("bid_deadline")
        if deadline:
            iso = re.match(r"^(\d{4}-\d{2}-\d{2})\b", deadline)
            human = re.match(r"^([A-Za-z]+) (\d{1,2}), (\d{4})\b", deadline)
            try:
                if iso:
                    due = date(iso.group(1))
                elif human:
                    months = "january february march april may june july august september october november december".split()
                    due = dt.date(int(human[3]), months.index(human[1].lower()) + 1, int(human[2]))
                else:
                    return False
            except ValueError:
                return False
            if due <= today:
                return False
        return True
    rows = sorted((r for r in feed["records"] if eligible(r)),
                  key=lambda r: r["source_date"], reverse=True)
    fresh = [r for r in rows if (today - date(r["source_date"])).days <= 4]
    older = [r for r in rows if (today - date(r["source_date"])).days > 4]
    return fresh + older[:max(0, feed.get("minimum_records", 0) - len(fresh))]


def select_live_rows(feed, today):
    """Show only dated, expressly open/restricted procurement, never project milestones."""
    candidates = [r for r in feed["records"] if r.get("bid_deadline") and
                  re.match(r"^(?:open|restricted)\b", r.get("stage", ""), re.I)]
    return select_public_rows({**feed, "records": candidates}, today)


def record_digest(row):
    payload = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_publication(path=DATA, editorial=EDITORIAL):
    """Require a saved source capture and a review tied to each exact release row."""
    result = validate(path)
    raw = Path(path).read_bytes()
    if not result["records"] or hashlib.sha256(raw).hexdigest() == LEGACY_FEED_SHA256:
        return result

    editorial = Path(editorial).resolve()
    proof_path = editorial / "publication-proof.json"
    if not proof_path.is_file() or proof_path.is_symlink() or proof_path.stat().st_size > MAX_BYTES:
        raise ValueError("PUBLICATION_PROOF_REQUIRED")
    proofs = json.loads(proof_path.read_text(encoding="utf-8"))
    if not isinstance(proofs, dict):
        raise ValueError("PROOF_MUST_BE_KEYED_BY_RECORD_ID")

    metric_fields = ("project_value_cad", "project_value_basis",
                     "construction_cost_estimate_cad", "construction_cost_basis",
                     "project_area_sqft_min", "project_area_basis",
                     "building_area_sqm", "building_area_basis",
                     "design_capacity_lpd", "design_capacity_basis",
                     "equipment_quantity_summary", "procurement_value_status",
                     "dwelling_units", "commercial_area_sqm")
    for row in json.loads(raw.decode("utf-8-sig"))["records"]:
        proof = proofs.get(row["id"])
        if not isinstance(proof, dict) or proof.get("record_sha256") != record_digest(row):
            raise ValueError(f"RECORD_SPECIFIC_APPROVAL_REQUIRED:{row['id']}")
        required = ("publisher", "capture_file", "capture_sha256", "captured_at",
                    "reviewer", "approved_at", "stage_as_of", "rights_basis")
        if not all(isinstance(proof.get(key), str) and proof[key].strip() for key in required):
            raise ValueError(f"INCOMPLETE_PUBLICATION_PROOF:{row['id']}")
        if not official_https(proof.get("rights_url")):
            raise ValueError(f"RIGHTS_SOURCE_REQUIRED:{row['id']}")
        corroboration = proof.get("independent_source_url")
        limitation = proof.get("verification_limitation")
        if corroboration:
            if not official_https(corroboration) or corroboration == row["source_url"]:
                raise ValueError(f"INVALID_CORROBORATION:{row['id']}")
        elif not isinstance(limitation, str) or not limitation.strip():
            raise ValueError(f"CORROBORATION_OR_LIMITATION_REQUIRED:{row['id']}")
        try:
            captured = dt.datetime.fromisoformat(proof["captured_at"])
            approved = dt.datetime.fromisoformat(proof["approved_at"])
        except ValueError as exc:
            raise ValueError(f"INVALID_REVIEW_TIMESTAMPS:{row['id']}") from exc
        if (captured.utcoffset() is None or approved.utcoffset() is None or approved < captured
                or not date(row["source_date"]) <= date(proof["stage_as_of"]) <= date(result["published_on"])):
            raise ValueError(f"INVALID_REVIEW_CHRONOLOGY:{row['id']}")
        expected_claims = {key: row.get(key) for key in PROOF_FIELDS}
        expected_metrics = {key: row.get(key) for key in metric_fields}
        if proof.get("metrics_reviewed") != expected_metrics:
            raise ValueError("REVIEWED_METRICS_DO_NOT_MATCH:" + row["id"])
        if (not all(expected_claims[key] for key in PROOF_FIELDS[:-2])
                or proof.get("reviewed_claims") != expected_claims):
            raise ValueError(f"REVIEWED_CLAIMS_DO_NOT_MATCH:{row['id']}")
        capture = editorial / proof["capture_file"]
        if (not capture.resolve().is_relative_to(editorial / "captures")
                or capture.is_symlink() or not capture.is_file()
                or capture.stat().st_size > MAX_BYTES
                or hashlib.sha256(capture.read_bytes()).hexdigest() != proof["capture_sha256"]):
            raise ValueError(f"SOURCE_CAPTURE_MISSING_OR_CHANGED:{row['id']}")
        metrics_capture_name = proof.get("metrics_capture_file")
        if metrics_capture_name:
            metrics_capture = editorial / metrics_capture_name
            if (not metrics_capture.resolve().is_relative_to(editorial / "captures")
                    or metrics_capture.is_symlink() or not metrics_capture.is_file()
                    or metrics_capture.stat().st_size > MAX_BYTES
                    or hashlib.sha256(metrics_capture.read_bytes()).hexdigest()
                    != proof.get("metrics_capture_sha256")):
                raise ValueError("METRICS_CAPTURE_MISSING_OR_CHANGED:" + row["id"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=DATA)
    parser.add_argument("--editorial", type=Path, default=EDITORIAL)
    args = parser.parse_args()
    print(json.dumps(validate_publication(args.file, args.editorial), indent=2))

if __name__ == "__main__":
    main()
