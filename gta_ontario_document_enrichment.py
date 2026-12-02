"""Daily review-only OCR enrichment of permission-cleared municipal document revisions."""
import argparse
import hashlib
import json
from pathlib import Path
from gta_ontario_alternative_documents import write

MAX_OCR_DOCUMENTS = 2
MAX_REVIEW_ROWS = 24

def run(output, approvals, *, extra=(), scan=None, captured=None, results=None, capture_approvals=None):
    from gta_ontario_municipal_document_collector import registry, permitted_source, allowed_document
    if scan is None:
        from gta_local_pdf_ocr import scan
    root = Path(output)
    cache = root / "evidence"
    cache.mkdir(parents=True, exist_ok=True)
    ledger = root / "DOCUMENT_REVISION_LEDGER.json"
    revisions = json.loads(ledger.read_text(encoding="utf-8")) if ledger.is_file() else {}
    sources = registry(extra)
    rows, errors, attempted = [], [], 0
    for ident, state in sorted(revisions.items(), key=lambda x: x[1].get("last_seen",""), reverse=True):
        sha = state.get("sha256","")
        if len(ident)!=64 or len(sha)!=64 or any(c not in "0123456789abcdef" for c in ident+sha):
            continue
        path = cache / (ident+"_"+sha+".json")
        try:
            if not path.is_file() or path.is_symlink() or path.stat().st_size > 20_000_000:
                continue
            row = json.loads(path.read_text(encoding="utf-8"))
            key = row["source_id"]
            approval = approvals.get(key,{})
            meta = sources.get(key)
            # Additional registered sources can be supplied in the daily source manifest.
            if meta is None or not permitted_source(meta,approval) or not allowed_document(row["source_url"],approval):
                continue
            if row["sha256"] != sha or row["city"] != meta["city"] or row["publication"] is not False:
                continue
            ocr_path = cache / (ident+"_"+sha+".ocr.json")
            ocr = {}
            if ocr_path.is_file() and not ocr_path.is_symlink():
                ocr = json.loads(ocr_path.read_text(encoding="utf-8"))
            if row.get("ocr_pending_pages") and not ocr and attempted < MAX_OCR_DOCUMENTS:
                pdf = cache / (ident+"_"+sha+".pdf")
                if pdf.is_file() and not pdf.is_symlink() and pdf.stat().st_size <= 15_000_000 and hashlib.sha256(pdf.read_bytes()).hexdigest()==sha:
                    attempted += 1
                    ocr = scan(cache,pdf.resolve())
                    if ocr.get("source_sha256") != sha:
                        raise ValueError("OCR_HASH_MISMATCH")
                    if ocr.get("pages_ocr_succeeded"):
                        write(ocr_path,ocr)
            excerpts = []
            for page in row.get("pages",[]):
                value = str(page.get("text") or "").strip()
                if value:
                    excerpts.append({"page":page["page"],"text":value[:1200],"kind":"PDF_TEXT"})
                if len(excerpts)>=8:
                    break
            for item in ocr.get("ocr_excerpts",[])[:4]:
                excerpts.append({"page":item["page"],"text":item["excerpt"][:400],"kind":"UNVERIFIED_OCR"})
            if excerpts:
                rows.append({"city":row["city"],"source_url":row["source_url"],"title":row.get("title",""),
                    "sha256":sha,"excerpts":excerpts,"publication_date":None,"publication":False,
                    "freshness":"UNKNOWN_NOT_ELIGIBLE_FOR_PUBLICATION","ocr_status":ocr.get("status","NOT_RUN"),
                    "verified_project":False,"verified_buyer":False})
            if len(rows)>=MAX_REVIEW_ROWS:
                break
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            errors.append({"revision":ident,"error_type":type(exc).__name__})
    # Existing capture lane already validated source host, PDF bytes and SHA.
    # Explicit reuse attestation is still required for a new analysis lane.
    captured = captured or {}
    capture_approvals = capture_approvals or {}
    capture_held = 0
    capture_added = 0
    seen = {(r["city"], r["sha256"]) for r in rows}
    for item in captured.get("documents", []):
        if item.get("status") not in ("CAPTURED_SOURCE_TEXT_REVIEW_ONLY", "NO_RELEVANT_EXTRACTABLE_TEXT_HOLD"):
            continue
        url = item.get("url", "")
        ap = capture_approvals.get(url, {})
        if ap.get("internal_research_reuse_allowed") is not True or not str(ap.get("rights_evidence", "")).strip():
            capture_held += 1
            continue
        identity = (item["city"], item["sha256"])
        if identity in seen:
            continue
        excerpts = [{"page": p["page"], "text": p["excerpt"], "kind": "PDF_TEXT"}
                    for p in item.get("segments", [])[:8]]
        ocr_status = "NOT_RUN"
        if item.get("text_poor_pages") and results is not None and attempted < MAX_OCR_DOCUMENTS:
            try:
                base = Path(results).resolve()
                pdf = base / item["local_pdf_path"]
                if (pdf.resolve().is_relative_to(base) and not any(p.is_symlink() for p in (pdf, *pdf.parents))
                        and pdf.is_file() and pdf.stat().st_size <= 15_000_000
                        and hashlib.sha256(pdf.read_bytes()).hexdigest() == item["sha256"]):
                    attempted += 1
                    ocr = scan(base, pdf.resolve())
                    if ocr.get("source_sha256") != item["sha256"]:
                        raise ValueError("OCR_HASH_MISMATCH")
                    ocr_status = ocr.get("status", "UNKNOWN")
                    excerpts.extend({"page": p["page"], "text": p["excerpt"], "kind": "UNVERIFIED_OCR"}
                                    for p in ocr.get("ocr_excerpts", [])[:4])
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                errors.append({"revision": item["sha256"], "error_type": type(exc).__name__})
        if excerpts:
            rows.append(dict(city=item["city"], source_url=url, title="Official captured municipal PDF",
                sha256=item["sha256"], excerpts=excerpts, publication_date=None, publication=False,
                freshness="UNKNOWN_NOT_ELIGIBLE_FOR_PUBLICATION", ocr_status=ocr_status,
                verified_project=False, verified_buyer=False))
            seen.add(identity)
            capture_added += 1
    # Keep permission holds visible rather than silently ignoring existing captures.
    report={"status":"REVIEW_ONLY","rows":rows,"ocr_attempted":attempted,"errors":errors,
            "publication":False,"verified_projects":0,"verified_buyers":0,
            "captured_pdf_rows_added":capture_added,"captured_pdf_permission_held":capture_held}
    write(root/"DOCUMENT_ENRICHMENT_REVIEW.json",report)
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--permissions",type=Path)
    p.add_argument("--sources",type=Path)
    p.add_argument("--results",type=Path)
    p.add_argument("--not-before",type=float)
    p.add_argument("--capture-permissions",type=Path)
    a=p.parse_args()
    approvals=json.loads(a.permissions.read_text(encoding="utf-8")) if a.permissions else {}
    extra=json.loads(a.sources.read_text(encoding="utf-8")) if a.sources else []
    captured={}
    if a.results is not None and a.not_before is not None:
        from gta_council_captured_pdf_bridge import review
        captured=review(a.results,not_before=a.not_before)
    capture_approvals=json.loads(a.capture_permissions.read_text(encoding="utf-8")) if a.capture_permissions else {}
    print(json.dumps(run(a.output,approvals,extra=extra,captured=captured,results=a.results,
                         capture_approvals=capture_approvals),ensure_ascii=True))

if __name__=="__main__":
    main()
