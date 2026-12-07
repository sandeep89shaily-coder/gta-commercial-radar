"""Read explicitly retained, proof-backed public release snapshots.

The private lifecycle register is never a publication source. Each snapshot
has its own original publication proof and captures. Only explicitly selected
record IDs are retained. Current release records supersede archived copies.
"""
import datetime as dt
import json
import re
from pathlib import Path

from validate_public_feed import validate_publication, record_digest

ARCHIVE = Path(__file__).resolve().parent.parent / "editorial" / "project_archive"


def retained_rows(today, root=None):
    root = Path(root if root is not None else ARCHIVE)
    if not root.exists():
        return []
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != 1:
        raise ValueError("Unsupported project archive schema")
    releases = manifest["releases"]
    revoked = manifest["revoked_record_ids"]
    if not isinstance(releases, list) or not isinstance(revoked, list) or not all(isinstance(x, str) and x for x in revoked):
        raise ValueError("Invalid project archive manifest")
    revoked = set(revoked)
    records = {}
    seen = set()
    for entry in releases:
        name = entry["snapshot"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", name) or name in seen:
            raise ValueError("Invalid or duplicate archive snapshot")
        seen.add(name)
        folder = root / name
        if folder.is_symlink() or not folder.resolve().is_relative_to(root.resolve()):
            raise ValueError("Unsafe archive snapshot")
        approved = dt.date.fromisoformat(entry["archive_approved_on"])
        if approved > today or not isinstance(entry.get("archive_reviewer"), str) or not entry["archive_reviewer"].strip():
            raise ValueError("Archive retention approval required")
        selected = entry["record_digests"]
        if not isinstance(selected, dict) or not selected:
            raise ValueError("Explicit retained records required")
        feed = folder / "opportunities.json"
        validate_publication(feed, folder)
        release = json.loads(feed.read_text(encoding="utf-8-sig"))
        issued = dt.date.fromisoformat(release["published_on"])
        if issued > approved:
            raise ValueError("Retention approval predates release")
        by_id = {row["id"]: row for row in release["records"]}
        for rid, digest in selected.items():
            if rid not in by_id or record_digest(by_id[rid]) != digest:
                raise ValueError("Archive record digest mismatch")
            if rid in revoked:
                continue
            prior = records.get(rid)
            if prior and prior[0] == issued and prior[1] != digest:
                raise ValueError("Conflicting archive versions on same release date")
            if prior is None or issued > prior[0]:
                records[rid] = (issued, digest, by_id[rid])
    return [value[2] for value in records.values()]


def project_rows(feed, today, root=None):
    historical = {row["id"]: row for row in retained_rows(today, root)}
    historical.update({row["id"]: row for row in feed["records"]})
    return sorted((row for row in historical.values()
                   if dt.date.fromisoformat(row["source_date"]) <= today),
                  key=lambda row: (row["source_date"], row["id"]), reverse=True)
