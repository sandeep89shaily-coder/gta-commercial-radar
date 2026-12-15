"""Evidence-only hiring and website change collection, using reviewed sources."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import requests
from robots_policy import evaluate
from gta_company_ats import normalize as normalize_ats, valid_endpoint

AGENT = "ComIntelResearch"
MAX_BYTES = 2_000_000
SIGNALS = {
    "expansion": r"\b(expansion|expand(?:ing|ed)?|new (?:plant|factory|facility|production line)|capacity increase)\b",
    "commissioning": r"\b(commissioning|start.?up|production launch|equipment installation)\b",
    "automation": r"\b(automation|robotics|controls engineer|PLC|capital equipment)\b",
    "maintenance": r"\b(shutdown|turnaround|maintenance (?:engineer|technician|planner))\b",
    "contract": r"\b(contract award|awarded (?:a|the) contract|new contract|supplier registration|request for proposal)\b",
    "restructuring": r"\b(acquisition|plant closure|facility closure|restructuring|layoffs)\b",
}
def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def norm(value):
    return " ".join(str(value).split())

def tags(value):
    return [k for k,p in SIGNALS.items() if re.search(p, value, re.I)]

class Page(HTMLParser):
    skip = {"script","style","nav","header","footer","aside","noscript","svg","form","template"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in self.skip:
            self.hidden.append(tag)
    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()
    def handle_data(self, data):
        if not self.hidden:
            value = norm(data)
            if value and not re.search(r"cookie preferences|accept all cookies|all rights reserved", value, re.I):
                self.parts.append(value)
def page_lines(html):
    parser = Page()
    parser.feed(html)
    return list(dict.fromkeys(parser.parts))

def atomic(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)

def read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default

def approved(source):
    url = urlparse(source.get("url",""))
    return (source.get("province") == "ON" and source.get("permission") == "approved"
            and bool(source.get("permission_evidence")) and url.scheme == "https"
            and bool(url.hostname) and not url.username and not url.password
            and source.get("kind") in {"website","hiring_json"}
            and (source.get("kind") != "hiring_json" or
                 valid_endpoint(source.get("url", ""), source.get("feed_format", "normalized"))))

def fetch(session, source):
    url = source["url"]
    allowed, reason = evaluate(session, url, AGENT, timeout=12)
    if not allowed:
        raise PermissionError(reason)
    with session.get(url, timeout=(10,20), allow_redirects=False, stream=True) as response:
        if response.status_code in (401,403,429):
            raise PermissionError("HTTP_"+str(response.status_code))
        if response.status_code != 200:
            raise ValueError("HTTP_"+str(response.status_code))
        body = bytearray()
        for part in response.iter_content(16384):
            body.extend(part)
            if len(body) > MAX_BYTES:
                raise ValueError("BODY_LIMIT")
        return body.decode(response.encoding or "utf-8", errors="replace")

def website_delta(old, body):
    lines = page_lines(body)
    if not lines:
        raise ValueError("EMPTY_CONTENT")
    # Store fingerprints, not a copy of the site. Only short material excerpts
    # are emitted for internal evidence review.
    current = sorted({digest(x) for x in lines})
    if old is None:
        return current, [], "BASELINE"
    seen = set(old)
    signals = [{"change":"material_text_added","excerpt":x[:180],"tags":tags(x)}
               for x in lines if digest(x) not in seen and tags(x)]
    return current, signals, "CHANGED" if current != old else "UNCHANGED"

def hiring_delta(old, body):
    data = json.loads(body)
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise ValueError("EXPECTED_JOBS_ARRAY")
    jobs = {}
    seen = set()
    # Validate the complete snapshot before advancing the previous baseline.
    # Duplicate IDs across provinces are ambiguous, not competing observations.
    for row in data["jobs"]:
        if (not isinstance(row, dict) or
                not isinstance(row.get("id"), (str, int)) or isinstance(row.get("id"), bool) or
                not str(row["id"]).strip() or
                not isinstance(row.get("title"), str) or not row["title"].strip() or
                not isinstance(row.get("province"), str) or not row["province"].strip()):
            raise ValueError("INVALID_JOB_RECORD")
        key = str(row["id"]).strip()
        if key in seen:
            raise ValueError("DUPLICATE_NORMALIZED_JOB_ID")
        seen.add(key)
        if row["province"] != "ON":
            continue
        job = {"title":norm(row["title"]), "city":norm(row.get("city","")),
               "url":norm(row.get("url","")), "published":norm(row.get("published",""))}
        jobs[key] = job
    if old is None:
        return jobs, [], "BASELINE"
    changes = []
    for key, job in jobs.items():
        if key not in old or old[key] != job:
            changes.append({"change":"new_posting" if key not in old else "updated_posting",
                            "job_id":key, **job, "tags":tags(job["title"])})
    # A missing vacancy is not evidence that a role was filled or a project closed.
    for key in old.keys() - jobs.keys():
        changes.append({"change":"no_longer_listed_unverified","job_id":key,
                        "title":old[key]["title"],"tags":[]})
    return jobs, changes, "CHANGED" if jobs != old else "UNCHANGED"

def run(results, registry, fetcher=fetch):
    results.mkdir(parents=True, exist_ok=True)
    state_path = results / "COMPANY_CHANGE_STATE.json"
    state = read_json(state_path, {})
    config = read_json(registry, {"sources":[]})
    sources = config["sources"]
    report = {"observed_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
              "registered_employers":len({str(s.get("employer")) for s in sources if s.get("employer")}),
              "registered_sources":len(sources),"verified_employers":0,"sources":[],
              "pending_providers":["Indeed","LinkedIn Jobs","Canada Job Bank"],
              "signals":[],"publication":"REVIEW_ONLY","paid_ai":False}
    employers = set()
    ids = set()
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT + "/1.0"
        for source in sources:
            sid = source.get("id")
            status = {"id":sid,"kind":source.get("kind"),"employer":source.get("employer"),"url":source.get("url")}
            if not sid or sid in ids or not source.get("employer") or not approved(source):
                status["status"] = "BLOCKED_UNAPPROVED_OR_INVALID"
            else:
                ids.add(sid)
                identity = digest(json.dumps([sid,source["employer"],source["kind"],source["url"]]))
                try:
                    body = fetcher(session, source)
                    if source["kind"] == "hiring_json":
                        body = normalize_ats(body, source.get("feed_format", "normalized"))
                    delta = website_delta if source["kind"] == "website" else hiring_delta
                    current, signals, label = delta(state.get(identity), body)
                    state[identity] = current
                    employers.add(source["employer"])
                    status["status"] = label
                    for signal in signals:
                        report["signals"].append({**signal,"employer":source["employer"],
                                                  "source_url":source["url"],"source_kind":source["kind"],
                                                  "classification":"UNVERIFIED_COMMERCIAL_SIGNAL"})
                except (requests.RequestException, ValueError, PermissionError) as exc:
                    status["status"] = "BLOCKED" if isinstance(exc,PermissionError) else "FAILED"
                    status["reason"] = str(exc)[:200]
                if fetcher is fetch:
                    time.sleep(1)
            report["sources"].append(status)
    report["verified_employers"] = len(employers)
    # Cross-lane matches are hypotheses, not confirmed projects.
    groups = {}
    for signal in report["signals"]:
        if signal["tags"]:
            groups.setdefault(signal["employer"],set()).add(signal["source_kind"])
    report["cross_lane_candidates"] = sorted(k for k,v in groups.items() if len(v)>1)
    report["status"] = ("NO_VERIFIED_SOURCES" if not employers else
                        "PARTIAL" if any(x["status"].startswith(("BLOCKED","FAILED")) for x in report["sources"])
                        else "REVIEW_ONLY")
    atomic(state_path, state)
    atomic(results / "COMPANY_CHANGE_REPORT.json", report)
    # The daily archive includes this deliberately limited summary, never the
    # registry, raw source URLs, job texts, exceptions or prior snapshot state.
    atomic(results / "GTA_RADAR_COMPANY_CHANGE_STATUS.json", {
        "observed_utc": report["observed_utc"],
        "status": report["status"],
        "registered_employers": report["registered_employers"],
        "registered_sources": report["registered_sources"],
        "verified_employers": report["verified_employers"],
        "source_status_counts": {
            label: sum(item["status"] == label for item in report["sources"])
            for label in sorted({item["status"] for item in report["sources"]})
        },
        "signal_count": len(report["signals"]),
        "cross_lane_candidate_count": len(report["cross_lane_candidates"]),
        "publication": "REVIEW_ONLY",
        "paid_ai": False,
    })
    return report

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--registry",type=Path)
    args = p.parse_args()
    registry = args.registry or args.results / "COMPANY_CHANGE_SOURCES.json"
    report = run(args.results,registry)
    print(json.dumps({k:report[k] for k in ("status","verified_employers","registered_employers")}))
    return 0 if report["status"] == "REVIEW_ONLY" else 2

if __name__ == "__main__":
    raise SystemExit(main())
