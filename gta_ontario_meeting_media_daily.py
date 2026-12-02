"""Daily bounded, rights-attested municipal media review. No publication."""
import argparse
import hashlib
import json
from pathlib import Path
from gta_ontario_alternative_documents import write, safe_url
from gta_local_caption_evidence import CITIES, parse_vtt
from gta_local_meeting_transcription import transcribe, AUDIO_FORMATS

MAX_INPUTS = 102
MAX_PER_RUN = 2
MAX_BYTES = 25_000_000

def run(workspace, output, *, fetcher=None, speech=transcribe):
    root=Path(workspace).resolve()
    out=Path(output)
    out.mkdir(parents=True,exist_ok=True)
    manifest=root/"municipal_meeting_media.json"
    ledger_path=out/"MEDIA_CURSOR.json"
    ledger=json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else {}
    rows=[]
    statuses=[]
    report={"status":"NO_AUTHORIZED_MEDIA_MANIFEST","configured_municipalities":len(CITIES),
            "municipalities":[{"city":c,"status":"NO_AUTHORIZED_MEDIA_INPUT"} for c in sorted(CITIES)],
            "rows":rows,"inputs":statuses,"publication":False,"verified_projects":0}
    if manifest.is_file() and not manifest.is_symlink() and manifest.stat().st_size<=250000:
        inputs=json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(inputs,list) or len(inputs)>MAX_INPUTS:
            raise ValueError("INVALID_MEDIA_MANIFEST")
        report["status"]="REVIEW_ONLY"
        approved=[]
        by_city={c["city"]:c for c in report["municipalities"]}
        for item in inputs:
            city=item.get("city")
            if city not in CITIES:
                continue
            if item.get("internal_research_reuse_allowed") is not True or not str(item.get("rights_evidence") or "").strip():
                by_city[city]["status"]="MEDIA_PERMISSION_REQUIRED"
                continue
            try:
                origin=safe_url(item["recording_url"])
                kind=item["kind"]
                if kind=="audio" and item.get("authorized_transcription") is not True:
                    raise PermissionError("TRANSCRIPTION_PERMISSION_REQUIRED")
                if kind not in ("caption","audio"):
                    raise ValueError("UNSUPPORTED_MEDIA_KIND")
                if item.get("file"):
                    candidate=root/item["file"]
                    if any(p.is_symlink() for p in (candidate,*candidate.parents)):
                        raise ValueError("SYMLINK_MEDIA_HELD")
                    path=candidate.resolve()
                    if not path.is_relative_to(root):
                        raise ValueError("MEDIA_OUTSIDE_WORKSPACE")
                    locator=str(path)
                else:
                    if item.get("automated_media_allowed") is not True:
                        raise PermissionError("AUTOMATED_MEDIA_PERMISSION_REQUIRED")
                    locator=safe_url(item["media_url"])
                ident=hashlib.sha256((city+"|"+kind+"|"+origin+"|"+locator).encode()).hexdigest()
                approved.append((ident,item,origin,locator))
                by_city[city]["status"]="AUTHORIZED_MEDIA_QUEUED"
            except (ValueError,KeyError,TypeError,OSError) as exc:
                by_city[city]["status"]="MEDIA_CONFIGURATION_HELD"
        approved.sort(key=lambda x:(ledger.get(x[0],0),x[0]))
        for ident,item,origin,locator in approved[:MAX_PER_RUN]:
            city=item["city"]
            kind=item["kind"]
            status={"city":city,"recording_url":origin,"status":"MEDIA_HELD"}
            statuses.append(status)
            ledger[ident]=max(ledger.values(),default=0)+1
            try:
                if item.get("file"):
                    path=Path(locator)
                    if not path.is_file() or path.stat().st_size>MAX_BYTES:
                        raise ValueError("MEDIA_MISSING_OR_TOO_LARGE")
                    if (kind=="caption" and path.suffix.lower()!=".vtt") or (kind=="audio" and path.suffix.lower() not in AUDIO_FORMATS):
                        raise ValueError("INVALID_MEDIA_EXTENSION")
                    raw=path.read_bytes()
                else:
                    if fetcher is None:
                        from gta_ontario_municipal_document_collector import Fetcher
                        fetcher=Fetcher()
                    raw,mime=fetcher(locator,2_000_000 if kind=="caption" else MAX_BYTES)
                    if kind=="caption" and mime not in ("text/vtt","text/plain","application/octet-stream"):
                        raise ValueError("CAPTION_MIME_HELD")
                    if kind=="audio" and not mime.startswith("audio/"):
                        raise ValueError("AUDIO_MIME_HELD")
                if len(raw)>(2_000_000 if kind=="caption" else MAX_BYTES):
                    raise ValueError("MEDIA_TOO_LARGE")
                digest=hashlib.sha256(raw).hexdigest()
                cache=out/(ident+"_"+digest+".json")
                if cache.is_file() and not cache.is_symlink():
                    row=json.loads(cache.read_text(encoding="utf-8"))
                    status["status"]="UNCHANGED_MEDIA_REVIEW_REUSED"
                else:
                    if kind=="caption":
                        cues=parse_vtt(raw.decode("utf-8-sig"))
                    else:
                        if item.get("authorized_transcription") is not True:
                            raise PermissionError("TRANSCRIPTION_PERMISSION_REQUIRED")
                        # The existing speech engine requires local files within its workspace.
                        suffix=Path(locator.split("?")[0]).suffix.lower()
                        if suffix not in AUDIO_FORMATS:
                            raise ValueError("UNSUPPORTED_AUDIO_EXTENSION")
                        import tempfile
                        with tempfile.TemporaryDirectory(dir=root) as tmp:
                            audio=Path(tmp)/("recording"+suffix)
                            audio.write_bytes(raw)
                            vtt,_=speech(root,audio,model=item["local_model_dir"],city=city,
                                         recording_url=origin,authorized=True)
                            cues=parse_vtt(vtt)
                    from gta_registered_document_evidence import TERMS
                    excerpts=[]
                    for cue in cues:
                        if TERMS.search(cue["text"]):
                            excerpts.append({"text":cue["text"][:800],"kind":"UNVERIFIED_"+kind.upper(),
                                             "start":cue["start"],"end":cue["end"]})
                        if len(excerpts)>=12:
                            break
                    row={"city":city,"source_url":origin,"title":"Municipal meeting "+kind,
                         "sha256":digest,"excerpts":excerpts,"publication":False,
                         "publication_date":None,"verified_project":False,"verified_buyer":False}
                    write(cache,row)
                    status["status"]="MEDIA_REVIEW_ONLY"
                if row.get("excerpts"):
                    rows.append(row)
                by_city[city]["status"]=status["status"]
            except Exception as exc:
                status["error_type"]=type(exc).__name__
                status["reason"]=str(exc)[:160]
                by_city[city]["status"]="MEDIA_HELD"
        write(ledger_path,ledger)
    write(out/"MEETING_MEDIA_REVIEW.json",report)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.workspace,a.output),ensure_ascii=True))
