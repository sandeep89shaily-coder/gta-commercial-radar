"""Bounded alternative source discovery for the 25 held Ontario municipalities.

Only publisher-approved endpoints can be polled. Results are supplemental
evidence, never application-coverage credits, new leads, or buyer claims.
"""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import re
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser

CITIES = (
    "Kingston", "Belleville", "Thunder Bay", "Bradford West Gwillimbury",
    "Woodstock", "Ingersoll", "Tillsonburg", "Orillia", "Innisfil", "Fort Erie",
    "Port Colborne", "Cornwall", "St. Thomas", "Stratford", "Sault Ste. Marie",
    "Leamington", "Quinte West", "London", "Sarnia", "Chatham-Kent",
    "Kitchener", "Clarington", "Vaughan", "Richmond Hill", "Newmarket",
)
# Publisher URLs verified independently; no guessed vendor API routes.
SOURCES = {
    "olt": ("olt", None, "https://jus-olt-prod.powerappsportals.com/en/e-status/"),
    "orillia": ("civicweb", "Orillia", "https://orillia.civicweb.net/Portal/MeetingInformation.aspx?Id=4640"),
    "belleville": ("civicweb", "Belleville", "https://citybellevilleon.civicweb.net/portal/"),
    "sarnia": ("civicweb", "Sarnia", "https://sarnia.civicweb.net/Portal/"),
    "clarington": ("escribe", "Clarington", "https://pub-clarington.escribemeetings.com/"),
    "kingston": ("council", "Kingston", "https://www.cityofkingston.ca/council-and-city-administration/council/council-meetings"),
    "ssm_archive": ("archive", "Sault Ste. Marie", "https://cityssm.github.io/council-agendas/sitemap.html"),
    "ssm_current": ("council", "Sault Ste. Marie", "https://saultstemarie.ca/government/city-council/council-agendas-minutes-and-schedule/"),
    "niagara": ("notice", None, "https://niagaranow.com/public-notices"),
    "fort_erie": ("notice", "Fort Erie", "https://www.forterie.ca/build-and-invest/planning-and-development/public-planning-notices/"),
}
AGENT = "ComIntel-AlternativeResearch/1.0"
LIMIT = 2_000_000
CASE = re.compile(r"\b(?:OLT|PL|MM|LC|DC|EL)[-\s]?\d{2}[-\s]?\d{4,7}\b", re.I)
DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
DOC = re.compile(r"(?:/document/\d+|/FileStream\.ashx\?|/Meeting\.aspx\?|/MeetingInformation\.aspx\?|\.pdf(?:$|\?))", re.I)
PROJECT = re.compile(r"planning|zoning|site plan|development|application|adjustment|industrial|commercial|notice", re.I)
AGENDA = re.compile(r"agenda|minutes|staff report|information package|planning|adjustment", re.I)
NIAGARA_HOSTS = {"www.forterie.ca": "Fort Erie", "forterie.ca": "Fort Erie",
                 "www.portcolborne.ca": "Port Colborne", "portcolborne.ca": "Port Colborne"}

def tidy(text):
    return " ".join(str(text).split())

def safe_url(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password or p.port not in (None, 443):
        raise ValueError("UNSAFE_URL")
    return urlunsplit((p.scheme, p.netloc.lower(), p.path, p.query, ""))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise PermissionError("REDIRECT_REQUIRES_REVIEW")

def read(url, limit=LIMIT):
    with build_opener(NoRedirect()).open(Request(safe_url(url), headers={"User-Agent": AGENT}), timeout=20) as r:
        raw = r.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("RESPONSE_TOO_LARGE")
    return raw.decode("utf-8-sig", errors="strict")

def fetch(url):
    p = urlsplit(safe_url(url))
    rules = RobotFileParser()
    try:
        raw = read("https://" + p.netloc + "/robots.txt", 250_000)
    except HTTPError as exc:
        # A missing robots file is not an affirmative access permission.
        raise PermissionError("ROBOTS_UNVERIFIED_" + str(exc.code)) from exc
    if not raw.strip():
        raise PermissionError("ROBOTS_EMPTY")
    rules.parse(raw.splitlines())
    if not rules.can_fetch(AGENT, url):
        raise PermissionError("ROBOTS_DENIED")
    return read(url)

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.links, self.rows, self.anchor, self.row = [], [], None, None
        self.skip = 0
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if self.skip:
            return
        if tag == "a":
            self.anchor = (dict(attrs).get("href", ""), [])
        if tag == "tr":
            self.row = []
    def handle_data(self, data):
        if self.skip:
            return
        if self.anchor is not None:
            self.anchor[1].append(data)
        if self.row is not None:
            self.row.append(data)
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if self.skip:
            return
        if tag == "a" and self.anchor is not None:
            href, bits = self.anchor
            self.links.append((tidy(" ".join(bits)), href))
            self.anchor = None
        if tag == "tr" and self.row is not None:
            self.rows.append(tidy(" ".join(self.row)))
            self.row = None

def parse(key, html, today):
    kind, city, index = SOURCES[key]
    page = Page(html)
    rows = {}
    def add(c, url, title, ident, event_date="", date_basis="UNKNOWN"):
        if c not in CITIES:
            return
        if event_date:
            try:
                if dt.date.fromisoformat(event_date) > today:
                    event_date, date_basis = "", "UNKNOWN"
            except ValueError:
                event_date, date_basis = "", "UNKNOWN"
        uid = hashlib.sha256((key + "|" + c + "|" + ident).encode()).hexdigest()[:24]
        rows[uid] = dict(source_id=key, city=c, evidence_id=uid, source_url=url,
                         source_index=index, title=tidy(title)[:240],
                         source_event_date=event_date, date_basis=date_basis,
                         publication_date=None, publication=False, commercial_candidate=False,
                         verified_buyer=False, verified_project=False,
                         evidence_level="INDEX_REFERENCE_REVIEW_ONLY",
                         local_application_coverage=False)
    if kind == "olt":
        # No invented hidden PowerApps API; only explicit case rows returned by publisher.
        for line in page.rows:
            cases = set(CASE.findall(line))
            matches = [c for c in CITIES if re.search(r"(?<!\w)" + re.escape(c) + r"(?!\w)", line, re.I)]
            if len(cases) == 1 and len(matches) == 1:
                case = next(iter(cases))
                add(matches[0], index, case, case.upper())
    else:
        for title, href in page.links:
            if not href or not title:
                continue
            try:
                url = safe_url(urljoin(index, href))
            except ValueError:
                continue
            p = urlsplit(url)
            same_host = p.hostname == urlsplit(index).hostname
            if key == "niagara":
                # Keep only official source links, no republishing third-party copy.
                c = NIAGARA_HOSTS.get(p.hostname)
                if c and p.path not in ("", "/") and not re.search(r"subscribe|contact|privacy", p.path, re.I):
                    add(c, url, "Official municipal notice reference", url)
            elif kind == "archive":
                date = DATE.search(title)
                if date and AGENDA.search(title) and p.hostname in ("cityssm.github.io", "github.com", "raw.githubusercontent.com"):
                    if p.hostname in ("github.com", "raw.githubusercontent.com") and not p.path.startswith("/cityssm/"):
                        continue
                    add(city, url, title, url, date.group(), "MEETING_DATE_NOT_PUBLICATION")
            elif kind == "notice":
                if same_host and url != index and PROJECT.search(title) and (DOC.search(url) or "notice" in p.path.lower()):
                    add(city, url, title, url)
            elif same_host and url != index and DOC.search(url) and AGENDA.search(title):
                add(city, url, title, url)
    return list(rows.values())

def write(path, payload):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        tmp = Path(f.name)
    tmp.replace(path)

def run(output, approvals, *, fetcher=fetch, today=None):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    today = today or dt.date.today()
    status = {}
    for key, (kind, city, url) in SOURCES.items():
        permission = approvals.get(key, {})
        item = dict(source_url=url, city=city, checked_date=today.isoformat(),
                    status="ACCESS_PERMISSION_UNVERIFIED", current_rows=0,
                    local_application_coverage=False, publication=False)
        if (isinstance(permission, dict) and permission.get("url") == url
                and permission.get("automated_research_allowed") is True
                and str(permission.get("rights_evidence", "")).strip()):
            try:
                rows = parse(key, fetcher(url), today)
                item["current_rows"] = len(rows)
                item["status"] = "REFERENCE_ROWS_RETRIEVED" if rows else "ZERO_REFERENCE_ROWS_UNVERIFIED"
                if rows:
                    dates = [r["source_event_date"] for r in rows if r["source_event_date"]]
                    item["latest_known_event_date"] = max(dates, default=None)
                    item["archive_stale"] = kind == "archive" and bool(dates) and (today - dt.date.fromisoformat(max(dates))).days > 5
                    write(output / (key + "_LAST_NONEMPTY.json"), rows)
            except Exception as exc:
                item["status"] = "ACCESS_OR_PARSE_FAILED"
                item["error"] = (type(exc).__name__ + ": " + str(exc))[:240]
        status[key] = item
    summary = dict(sources=status, targeted_municipalities=list(CITIES),
                   verified_new_leads=0, new_full_municipal_connections=0, publication=False)
    write(output / "ALTERNATIVE_SOURCE_STATUS.json", summary)
    return summary

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--approvals", type=Path)
    a = p.parse_args()
    permissions = json.loads(a.approvals.read_text(encoding="utf-8")) if a.approvals else {}
    if not isinstance(permissions, dict):
        p.error("Approval manifest must be a JSON object")
    print(json.dumps(run(a.output, permissions), indent=2))

if __name__ == "__main__":
    main()
