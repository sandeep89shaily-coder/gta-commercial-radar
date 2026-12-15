"""Build an uncapped, review-only organization worklist from the lifecycle corpus."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PLACEHOLDERS = {"unknown", "not confirmed", "tenant/operator not confirmed", "not identified", "not disclosed", "n/a", "none"}
ROLE = re.compile(r"^\s*[-*]?\s*(?:\*\*)?(owner(?:/proponent)?|proponent|operator|(?:prime |general )?contractor|consultant|supplier|equipment supplier|project owner|engineering consultant)\s*(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+)$", re.I)
URL = re.compile(r"https?://[^\s<>\"')\]]+")

def key(name):
    return " ".join(str(name).casefold().split())

def clean(value):
    return " ".join(str(value or "").strip(" *").split())

def links(value):
    return sorted({x.rstrip(".,;") for x in URL.findall(value or "") if urlparse(x).hostname})


# Only explicit participant columns, not arbitrary project/equipment names.
PARTY_COLUMN = re.compile(r"^(?:organization|organisation|company|entity|party|participant|owner|proponent|operator|contractor|consultant|supplier|award / participant|owner/participant|awardee|awarded to|named organization|organization / company|organization / role|company / organization|organization/party)$", re.I)
UNCERTAIN_PARTY = re.compile(r"\b(?:not (?:verified|confirmed|identified|disclosed|known|retrieved|established)|unknown|unverified|no winner|no award|to be determined|not applicable|not available)\b", re.I)

def table_parties(body):
    lines = body.splitlines()
    columns = []
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            columns = []
            continue
        cells = [clean(c) for c in line.strip().strip("|").split("|")]
        if i+1 < len(lines) and re.fullmatch(r"[\s|:\-]+", lines[i+1]) and "|" in lines[i+1]:
            columns = [(j, c) for j, c in enumerate(cells) if PARTY_COLUMN.fullmatch(c)]
            continue
        if re.fullmatch(r"[\s|:\-]+", line):
            continue
        for j, role in columns:
            if j >= len(cells):
                continue
            name = cells[j]
            # Preserve joint-venture labels and ambiguous compound names verbatim.
            if name and len(name) <= 180 and not UNCERTAIN_PARTY.search(name) and not URL.search(name):
                yield name, "table:" + role.casefold()


def build(master, briefs, dossiers, reviewed_mentions=()):
    manual = {}
    for mention in reviewed_mentions:
        manual.setdefault(mention['dossier_id'], []).append(mention)
    candidates, documents = {}, []
    crosswalk = master.get("public_record_crosswalk", {})
    def add(name, role, doc):
        name = clean(name)
        k = key(name)
        if not k or k in PLACEHOLDERS:
            return
        item = candidates.setdefault(k, {"name":name,"identity_status":"REVIEW_REQUIRED",
            "official_website":None,"career_endpoint":None,"access_status":"PENDING_VERIFICATION",
            "project_ids":set(),"document_ids":set(),"reported_roles":set()})
        item["document_ids"].add(doc["id"])
        if doc.get("project_id"):
            item["project_ids"].add(doc["project_id"])
        item["reported_roles"].add(role)
        doc["organization_candidates"].append(name)
    for row in briefs:
        rid = row["id"]
        doc = {"id":"brief:"+rid,"project_id":crosswalk.get(rid,{}).get("project_id"),
               "title":row.get("title"),"location":row.get("city"),
               "organization_candidates":[],
               "evidence_urls":links(" ".join(str(row.get(k) or "") for k in ("source_url","contact_source_url"))),
               "review_status":"PARTY_AND_SOURCE_REVIEW_REQUIRED"}
        add(row.get("company"), "reported_company_field", doc)
        documents.append(doc)
    for row in dossiers:
        rid = row["id"]
        body = row.get("markdown","")
        doc = {"id":"dossier:"+rid,"project_id":row.get("lc_id") or crosswalk.get(row.get("record_id"),{}).get("project_id"),
               "title":row.get("title"),"organization_candidates":[],"evidence_urls":links(body),
               "review_status":"FULL_DOSSIER_PARTY_REVIEW_REQUIRED"}
        for line in body.splitlines():
            match = ROLE.match(line)
            if match:
                # Keep exact role text for human resolution, not speculative split/merges.
                add(match.group(2), match.group(1).casefold(), doc)
        for name, role in table_parties(body):
            add(name, role, doc)
        for mention in manual.get(rid, []):
            add(mention['name'], 'reviewed_narrative:' + mention['role'], doc)
        documents.append(doc)
    linked = {d["project_id"] for d in documents if d.get("project_id")}
    project_review = [{"id":p["id"],"label":p["name"],"location":p.get("location"),
                       "public_record_ids":p.get("public_record_ids",[]),
                       "has_extracted_document_link":p["id"] in linked,
                       "status":"REVIEW_REQUIRED"} for p in master["projects"]]
    for item in candidates.values():
        for field in ("project_ids","document_ids","reported_roles"):
            item[field] = sorted(item[field])
    for doc in documents:
        doc["organization_candidates"] = sorted(set(doc["organization_candidates"]))
    return {"status":"REVIEW_ONLY_NOT_APPROVED_FOR_FETCH",
            "counts":{"registered_projects":len(project_review),"briefs":len(briefs),
                      "dossiers":len(dossiers),"documents":len(documents),
                      "candidate_labels":len(candidates),
                      "documents_without_candidate":sum(not d["organization_candidates"] for d in documents),
                      "projects_without_extracted_document_link":len(project_review)-len({p["id"] for p in project_review}&linked),
                      "verified_official_domains":0,"verified_career_endpoints":0},
            "organizations":sorted(candidates.values(),key=lambda r:key(r["name"])),
            "documents":documents,"project_review":project_review,
            "limitations":["Exact normalized labels are not verified corporate identities.",
                "Explicit participant table cells are included as candidates; prose and ambiguous cells still require review. Project titles are not presumed company names.",
                "Evidence URLs may belong to regulators, press or other third parties; never auto-approve.",
                "No automated scraping permissions inferred. No unrelated employer expansion."]}

def alias_review_key(name):
    # Similar names are review candidates only: never collapse subsidiaries or JVs.
    value = key(name)
    if re.search(r"[/;]|\b(?:joint venture|jv|consortium)\b", value):
        return None
    value = re.sub(r"[^\w\s]", " ", value)
    words = value.split()
    while words and words[-1] in {"inc", "incorporated", "ltd", "limited", "corp", "corporation", "llc", "llp", "lp"}:
        words.pop()
    return " ".join(words) if words else None


def identity_review(report, endpoint_rows):
    # Only exact normalized label matches are attached. Shared domains are not legal identity proof.
    endpoints = {}
    for row in endpoint_rows:
        endpoints.setdefault(key(row["name"]), []).append(row)
    groups = {}
    for row in report["organizations"]:
        alias = alias_review_key(row["name"])
        if alias:
            groups.setdefault(alias, []).append(row["name"])
        matches = endpoints.get(key(row["name"]), [])
        row["manual_endpoint_review"] = matches
        row["identity_status"] = "ENDPOINT_REVIEW_PRESENT" if matches else "REVIEW_REQUIRED"
    report["possible_alias_groups"] = [
        {"review_key": k, "labels": sorted(v), "status": "UNCONFIRMED_DO_NOT_MERGE"}
        for k, v in sorted(groups.items()) if len(v) > 1
    ]
    report["unmatched_endpoint_reviews"] = [
        row for row in endpoint_rows if key(row["name"]) not in
        {key(item["name"]) for item in report["organizations"]}
    ]
    report["counts"].update({
        "possible_alias_groups": len(report["possible_alias_groups"]),
        "labels_in_possible_alias_groups": sum(len(g["labels"]) for g in report["possible_alias_groups"]),
        "exact_labels_with_manual_endpoint_review": sum(bool(r["manual_endpoint_review"]) for r in report["organizations"]),
        "manual_endpoint_reviews": len(endpoint_rows),
        "unmatched_endpoint_reviews": len(report["unmatched_endpoint_reviews"]),
        "automatically_merged_legal_identities": 0,
        "automated_sources_approved": 0,
    })
    return report


def extract(root=ROOT, today=None):
    # Reuse the same publication/archive rules as the lifecycle website.
    root = Path(root)
    sys.path.insert(0,str(root/"website"))
    from project_archive import project_rows
    from detailed_dossiers import load_dossiers
    from build_seo_pages import lifecycle_items
    today = today or dt.date.today()
    feed = json.loads((root/"website/data/opportunities.json").read_text(encoding="utf-8"))
    master = json.loads((root/"editorial/lifecycle-master-register.json").read_text(encoding="utf-8"))
    rows = lifecycle_items(project_rows(feed,today,root/"editorial/project_archive"))
    dossiers = load_dossiers(root/"website",linked_root=root/"website",today=today)
    review_path = root/'editorial/company-dossier-party-review.json'
    mentions = json.loads(review_path.read_text(encoding='utf-8'))['mentions'] if review_path.is_file() else []
    report = build(master,rows,dossiers,mentions)
    endpoint_path = root/'editorial/company-organization-endpoint-review.json'
    endpoint_rows = json.loads(endpoint_path.read_text(encoding='utf-8'))['organizations'] if endpoint_path.is_file() else []
    return identity_review(report, endpoint_rows)

def run_review(results, *, root=ROOT, today=None, directory_live=False, directory_batches=3):
    """Refresh local evidence and counts. The daily runner always uses offline mode."""
    results, root = Path(results), Path(root)
    today = today or dt.date.today()
    if not 1 <= directory_batches <= 10:
        raise ValueError("Invalid directory batch count")
    report = extract(root, today=today)
    results.mkdir(parents=True,exist_ok=True)
    path = results/"COMPANY_ORGANIZATION_REVIEW.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    tmp.replace(path)
    from gta_company_endpoint_discovery import write as write_discovery
    directory_path = results / "COMPANY_LICENSED_DIRECTORY_EVIDENCE.json"
    directory_rows = json.loads(directory_path.read_text(encoding="utf-8"))["organizations"] if directory_path.is_file() else []
    from gta_company_wikidata import refresh, read, save
    # Reuse screened pilot cache on desktop; preserve newer local observations.
    seed_path = root / 'editorial/company-wikidata-cache-seed.json'
    cache_path = results / 'COMPANY_WIKIDATA_CACHE.json'
    seed = read(seed_path, {})
    local = read(cache_path, {})
    merged = dict(local)
    for name, entry in seed.items():
        if name not in local or entry['checked'] > local[name].get('checked', ''):
            merged[name] = entry
    if merged != local:
        save(cache_path, merged)
    approved_path = root / "editorial/company-public-directory-names.json"
    approved_names = read(approved_path, {}).get("names", [])
    if directory_live:
        wikidata_rows, directory_summary = refresh(report, approved_names, results, max_batches=directory_batches, today=today)
    else:
        # Reuse fresh cached evidence without network access.
        wikidata_rows, directory_summary = refresh(report, approved_names, results, max_batches=0, today=today)
    discovery = write_discovery(report, results, directory_rows + wikidata_rows)
    summary = {
        "status": "REVIEW_ONLY_NOT_APPROVED_FOR_FETCH",
        "review_date": today.isoformat(),
        "directory_live_requested": directory_live,
        "organization_counts": report["counts"],
        "endpoint_counts": discovery["counts"],
        "directory_counts": directory_summary,
        "publication": False,
        "outreach_authorized": False,
    }
    save(results / "GTA_RADAR_COMPANY_ORGANIZATION_STATUS.json", summary)
    return summary

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--directory-live", action="store_true", help="Opt in to free public directory lookup")
    p.add_argument("--directory-batches", type=int, choices=range(1, 11), default=3, help="Bounded directory requests per run")
    args = p.parse_args()
    summary = run_review(args.results, root=args.root,
                         directory_live=args.directory_live,
                         directory_batches=args.directory_batches)
    print(json.dumps({"directory_lookup": summary["directory_counts"]}))
    print(json.dumps(summary["organization_counts"]))
    print(json.dumps({"endpoint_discovery": summary["endpoint_counts"]}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
