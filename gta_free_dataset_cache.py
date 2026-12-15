"""Bounded conditional retrieval of the official federal grants CSV.

Raw snapshots stay in a separately configured local cache, not results or Git.
No scraping, API keys, paid services, or automatic publication.
"""
from __future__ import annotations
import argparse,csv,datetime as dt,hashlib,json,shutil,time
from pathlib import Path
from http.client import HTTPException, IncompleteRead
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from gta_federal_grant_intelligence import REQUIRED
ROOT=Path(__file__).resolve().parent
URL="https://open.canada.ca/data/dataset/432527ab-7aac-45b5-81d6-7597107a7013/resource/1d15a62f-5656-49ad-8c88-f40ce689d831/download/grants.csv"
MAX_BYTES=4_000_000_000
CHUNK=1024*1024
MIN_CHECK_INTERVAL=dt.timedelta(days=1)
MIN_FULL_INTERVAL=dt.timedelta(days=7)
def approved(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname=="open.canada.ca" and p.port in {None,443} and not p.username and not p.password
class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not approved(newurl):raise ValueError("Unapproved redirect destination")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def open_source(req):
    return build_opener(SameHostRedirect()).open(req,timeout=60)
def save(path,value):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value,indent=2),encoding="utf-8")
    tmp.replace(path)
def check_header(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        header=next(csv.reader(f),[])
        if not REQUIRED.issubset(header):raise ValueError("Official CSV schema mismatch")
        if not next(csv.reader(f),[]):raise ValueError("Empty CSV")
def check_chunked_csv(path):
    # HTTP chunk framing establishes transport completion, not publisher completeness.
    # A second bounded-memory structural pass rejects malformed or incomplete rows.
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        header = next(reader, [])
        if not REQUIRED.issubset(header) or len(set(header)) != len(header):
            raise ValueError("Official CSV schema mismatch")
        count = 0
        for row in reader:
            if len(row) != len(header):
                raise ValueError("CSV row width mismatch")
            count += 1
        if not count:
            raise ValueError("Empty CSV")
        return count

def refresh(cache,*,now=None,opener=None,max_bytes=MAX_BYTES):
    now=now or dt.datetime.now(dt.timezone.utc)
    root=Path(cache).resolve()
    if root.is_relative_to(ROOT) or any(p.name.upper()=="GTA_RADAR_RESULTS" for p in (root,*root.parents)):
        raise ValueError("Use a separate cache outside repository and results")
    root.mkdir(parents=True,exist_ok=True)
    target=root/"grants.csv";meta=root/"grants.download.json";part=root/"grants.csv.part"
    prior=json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    def stamp(key):
        return dt.datetime.fromisoformat(prior[key]) if prior.get(key) else None
    available=target.is_file() and prior.get("bytes")==target.stat().st_size and prior.get("source_url")==URL
    def result(status,**extra):
        return {"status":status,"cache_available":available,"source_url":URL,"publication":False,**extra}
    if stamp("last_attempt_utc") and now-stamp("last_attempt_utc")<MIN_CHECK_INTERVAL:
        return result("CHECK_INTERVAL_HOLD")
    validators=available and (prior.get("etag") or prior.get("last_modified"))
    if available and not validators and stamp("downloaded_utc") and now-stamp("downloaded_utc")<MIN_FULL_INTERVAL:
        return result("NO_VALIDATORS_WEEKLY_REFRESH_HOLD")
    if shutil.disk_usage(root).free<max_bytes+CHUNK:
        return result("INSUFFICIENT_CACHE_DISK")
    headers={"User-Agent":"ComIntel-OpenData-Review/1.0","Accept":"text/csv,application/octet-stream","Accept-Encoding":"identity"}
    if validators:
        if prior.get("etag"):headers["If-None-Match"]=prior["etag"]
        if prior.get("last_modified"):headers["If-Modified-Since"]=prior["last_modified"]
    prior["last_attempt_utc"]=now.isoformat()
    save(meta,prior)
    try:
        try:response=(opener or open_source)(Request(URL,headers=headers))
        except HTTPError as exc:
            if exc.code==304 and available and validators:
                prior["last_validated_utc"]=now.isoformat();save(meta,prior)
                return result("NOT_MODIFIED")
            raise
        with response as resp:
            if not approved(resp.geturl()):raise ValueError("Unapproved download destination")
            if getattr(resp,"status",200)!=200:raise ValueError("Unexpected HTTP status")
            length=resp.headers.get("Content-Length")
            transfer = str(resp.headers.get("Transfer-Encoding", "")).strip().lower()
            if transfer == "chunked" and not length and getattr(resp, "chunked", False) is True:
                expected = None
                transfer_basis = "HTTP_CHUNKED_FRAMING"
            else:
                if transfer or not length or not length.isdigit():
                    raise ValueError("Content-Length required for snapshot completeness")
                expected = int(length)
                if not 0 < expected <= max_bytes:
                    raise ValueError("Download exceeds allowed size")
                transfer_basis = "CONTENT_LENGTH"
            if resp.headers.get("Content-Encoding","identity").lower()!="identity":raise ValueError("Unexpected content encoding")
            digest=hashlib.sha256();count=0;started=time.monotonic()
            with part.open("wb") as out:
                while True:
                    block=resp.read(CHUNK)
                    if not block:break
                    count+=len(block)
                    if count > max_bytes or (expected is not None and count > expected) or time.monotonic()-started>7200:raise ValueError("Download bounds exceeded")
                    digest.update(block);out.write(block)
            if expected is not None and count != expected:raise ValueError("Incomplete response")
            rows_checked = None
            if expected is None:
                rows_checked = check_chunked_csv(part)
            else:
                check_header(part)
            # Replace only after length and header checks; no assumption that
            # a valid snapshot proves publisher completeness or new awards.
            updated={"source_url":URL,"bytes":count,"sha256":digest.hexdigest(),"etag":resp.headers.get("ETag"),"last_modified":resp.headers.get("Last-Modified"),"downloaded_utc":now.isoformat(),"last_validated_utc":now.isoformat(),"last_attempt_utc":now.isoformat(),"transfer_basis":transfer_basis,"structural_rows_checked":rows_checked}
            part.replace(target)
            save(meta,updated)
            return result("DOWNLOADED_SCHEMA_HEADER_VALIDATED",cache_available=True,bytes=count,sha256=updated["sha256"],transfer_basis=transfer_basis,structural_rows_checked=rows_checked)
    except (OSError,ValueError,UnicodeError,csv.Error,HTTPException) as exc:
        # Report a finite diagnostic code; never export raw exceptions or URLs with secrets.
        known = {
            "Unapproved redirect destination": "UNAPPROVED_REDIRECT",
            "Unapproved download destination": "UNAPPROVED_DESTINATION",
            "Unexpected HTTP status": "UNEXPECTED_HTTP_STATUS",
            "Content-Length required for snapshot completeness": "MISSING_CONTENT_LENGTH",
            "Download exceeds allowed size": "SIZE_LIMIT",
            "Unexpected content encoding": "CONTENT_ENCODING",
            "Download bounds exceeded": "TRANSFER_LIMIT",
            "Incomplete response": "INCOMPLETE_RESPONSE",
            "Official CSV schema mismatch": "SCHEMA_MISMATCH",
            "Empty CSV": "EMPTY_CSV",
            "CSV row width mismatch": "SCHEMA_ROW_WIDTH_MISMATCH",
        }
        reason = known.get(str(exc), "HTTP_ERROR" if isinstance(exc, HTTPError) else "INCOMPLETE_RESPONSE" if isinstance(exc, IncompleteRead) else "UNCLASSIFIED")
        return result("DOWNLOAD_HELD",error_type=type(exc).__name__,error_reason=reason,
                      **({"http_status": exc.code} if isinstance(exc, HTTPError) else {}))
    finally:
        part.unlink(missing_ok=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,required=True)
    a=parser.parse_args()
    print(json.dumps(refresh(a.cache),indent=2))
