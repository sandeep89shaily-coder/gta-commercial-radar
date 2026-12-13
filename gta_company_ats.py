"""Normalize explicitly approved public ATS feeds to the existing Ontario job schema."""
from __future__ import annotations
import json
import re
from urllib.parse import urlparse, parse_qs

FORMATS = {"normalized", "greenhouse", "lever"}
def valid_endpoint(url, fmt):
    if fmt == "normalized":
        return True
    p = urlparse(url)
    if p.fragment or p.port not in (None, 443):
        return False
    if fmt == "greenhouse":
        return (p.hostname == "boards-api.greenhouse.io" and not p.query and
                bool(re.fullmatch(r"/v1/boards/[A-Za-z0-9_-]+/jobs/?", p.path)))
    if fmt == "lever":
        return (p.hostname in {"api.lever.co", "api.eu.lever.co"} and
                parse_qs(p.query, keep_blank_values=True) == {"mode":["json"]} and
                bool(re.fullmatch(r"/v0/postings/[A-Za-z0-9_-]+/?", p.path)))
    return False

def ontario_location(value):
    # Explicit province only, not guesses from city names or Canada-wide remote jobs.
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    m = re.fullmatch(r"([^,;/|]+),\s*(?:ON|Ontario)(?:,\s*Canada)?", value, re.I)
    return m.group(1).strip() if m else None

def normalize(body, fmt):
    if fmt == "normalized":
        return body
    data = json.loads(body)
    if fmt == "greenhouse":
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
            raise ValueError("INVALID_GREENHOUSE_RESPONSE")
        rows = data["jobs"]
        total = data.get("meta", {}).get("total")
        if total is not None and total != len(rows):
            raise ValueError("INCOMPLETE_GREENHOUSE_SNAPSHOT")
    elif fmt == "lever":
        if not isinstance(data, list):
            raise ValueError("INVALID_LEVER_RESPONSE")
        rows = data
    else:
        raise ValueError("UNKNOWN_FEED_FORMAT")
    out = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("INVALID_ATS_RECORD")
        if fmt == "greenhouse":
            identifier, title, url = row.get("id"), row.get("title"), row.get("absolute_url")
            location = row.get("location")
            if not isinstance(location, dict):
                raise ValueError("INVALID_GREENHOUSE_LOCATION")
            locations = [location.get("name")]
        else:
            identifier, title, url = row.get("id"), row.get("text"), row.get("hostedUrl")
            cats = row.get("categories")
            if not isinstance(cats, dict):
                raise ValueError("INVALID_LEVER_LOCATION")
            locations = cats.get("allLocations") or [cats.get("location")]
            if not isinstance(locations, list):
                raise ValueError("INVALID_LEVER_LOCATIONS")
        if identifier is None or not str(identifier).strip() or not isinstance(title, str) or not title.strip():
            raise ValueError("INVALID_ATS_ID_OR_TITLE")
        if str(identifier) in seen:
            raise ValueError("DUPLICATE_ATS_ID")
        seen.add(str(identifier))
        if not all(isinstance(v, str) and v.strip() for v in locations):
            raise ValueError("MISSING_ATS_LOCATION")
        cities = sorted({city for v in locations if (city := ontario_location(v))})
        if not cities:
            continue
        if not isinstance(url, str) or urlparse(url).scheme != "https" or not urlparse(url).hostname:
            raise ValueError("INVALID_ATS_JOB_URL")
        out.append({"id":str(identifier),"title":title,"province":"ON",
                    "city":"; ".join(cities),"url":url,"published":""})
    return json.dumps({"jobs":out})
