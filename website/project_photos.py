"""Curated project and representative photos, with explicit evidence limits."""
import html
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PHOTOS = json.loads((ROOT / "data/project-photos.json").read_text(encoding="utf-8"))
CONTEXT_PHOTOS = json.loads((ROOT / "data/representative-photos.json").read_text(encoding="utf-8"))
ALIASES = {"lifecycle:LC-168": "C036"}
MAX_BYTES = 500_000


def context_candidates(row):
    """Match substantive title or explicit owner; never infer an owner from city alone."""
    row = row or {}
    owner = str(row.get("company") or "").casefold().strip()
    title = str(row.get("title") or "").casefold()
    candidates = []
    # More useful infrastructure context precedes general owner buildings.
    if re.search(r"\b(?:wastewater|waste water|sewage|sewer pumping|sewage pumping)\b", title):
        candidates.append("wastewater-context")
    if re.search(r"\b(?:bridge construction|bridge replacement|bridge rehabilitation|bridge widening|bridge repairs?|bridge reconstruction)\b", title):
        candidates.append("bridge-context")
    # A Metrolinx project can use network context, but not imply the exact line.
    if re.search(r"\b(?:metrolinx|go transit)\b", owner) or re.search(r"\b(?:go transit|go expansion|go rail|go station|go train)\b", title):
        candidates.append("go-rail-context")
    # Scope-specific visual context is preferred to an unrelated branded building.
    for key, pattern in (
        ("cnc-context", r"\b(?:cnc|toolroom lathes?|machining cent(?:re|er)s?|precision machining)\b"),
        ("transformer-context", r"\b(?:substation|transformer|switchyard|transmission line|electrical feeder)\b"),
        ("wind-context", r"\b(?:wind farm|wind power|wind energy|wind turbines?)\b"),
        ("hospital-context", r"\b(?:hospital|medical cent(?:re|er)|healthcare facility)\b"),
        ("mining-context", r"\b(?:mine|mining|mineral exploration|gold exploration|exploration drilling|drilling authorization|drilling permit|geochemical exploration|exploration program)\b"),
        ("warehouse-context", r"\b(?:warehouse|warehousing|distribution cent(?:re|er)|fulfill?ment cent(?:re|er)|logistics facility|industrial storage|industrial (?:two-building|multi-building) development)\b"),
        ("manufacturing-context", r"\b(?:manufacturing|factory|production plant|production facility|industrial plant|food processing)\b"),
    ):
        if re.search(pattern, title):
            candidates.append(key)
    for city in ("toronto", "brampton", "mississauga"):
        if re.match(r"^(?:city of " + city + r"|" + city + r" city council)(?:$|[\s,/—–-])", owner):
            candidates.append(city + "-city-hall")
    return candidates


def photo_choice(identity, out, row=None):
    if out is None:
        return None
    exact = PHOTOS.get(ALIASES.get(identity, identity))
    candidates = [(exact, "project / facility context")] if exact else []
    candidates += [(CONTEXT_PHOTOS[key], "representative context") for key in context_candidates(row)]
    for item, kind in candidates:
        path = "project-images/" + item["name"] + ".jpg"
        if (Path(out) / path).is_file():
            return {**item, "path": "/" + path, "kind": kind}
    return None


def write_photo_map(rows, out):
    """Public board uses identical choices as profiles; only existing local assets."""
    choices = {}
    for row in rows:
        item = photo_choice(row["id"], out, row)
        if item:
            choices[row["id"]] = {k: item[k] for k in ("path", "kind", "caption", "source", "credit", "license", "license_label")}
            choices[row["id"]]["width"] = item.get("width", 960)
            choices[row["id"]]["height"] = item.get("height", 640)
    (Path(out) / "project-photo-map.json").write_text(json.dumps(choices, ensure_ascii=False), encoding="utf-8")
    print(f"Photo map: {len(choices)} of {len(rows)} published briefs have available images.")
    return choices


def photo_markup(identity, out, row=None):
    item = photo_choice(identity, out, row)
    if not item:
        return ""
    path = item["path"].lstrip("/")
    e = html.escape
    return ('<figure class="project-photo" data-photo-kind="' + e(item["kind"]) + '"><img src="/' + e(path, quote=True)
            + '" alt="' + e(item["caption"], quote=True)
            + '" width="' + str(item.get("width", 960)) + '" height="' + str(item.get("height", 640)) + '" loading="lazy" decoding="async">'
            + '<figcaption>' + e(item["caption"]) + ' · <a href="'
            + e(item["source"], quote=True) + '" rel="noopener noreferrer">'
            + e(item["credit"]) + '</a> · <a href="' + e(item["license"], quote=True)
            + '" rel="noopener noreferrer">' + e(item["license_label"])
            + '</a> · Wikimedia Commons image (display size may be adjusted).</figcaption></figure>')


def fetch_photos(out):
    """Fetch only editorially selected URLs; missing images must not block publishing."""
    directory = Path(out) / "project-images"
    directory.mkdir(parents=True, exist_ok=True)
    for item in list(PHOTOS.values()) + list(CONTEXT_PHOTOS.values()):
        target = directory / (item["name"] + ".jpg")
        try:
            if urlparse(item["url"]).hostname not in {"upload.wikimedia.org", "thumb.wikimedia.org"}:
                raise ValueError("Unapproved image host")
            request = Request(item["url"], headers={"User-Agent": "ComIntel project photo publisher (info@comintel.ca)"})
            with urlopen(request, timeout=15) as response:
                if urlparse(response.geturl()).hostname not in {"upload.wikimedia.org", "thumb.wikimedia.org"}:
                    raise ValueError("Unexpected image redirect")
                payload = response.read(MAX_BYTES + 1)
                if len(payload) > MAX_BYTES or response.headers.get_content_type() != "image/jpeg" or not payload.startswith(b"\xff\xd8") or not payload.endswith(b"\xff\xd9"):
                    raise ValueError("Unexpected image format or size")
            target.write_bytes(payload)
        except Exception as exc:
            print("Photo omitted:", item["name"], type(exc).__name__)
            target.unlink(missing_ok=True)


if __name__ == "__main__":
    import sys
    fetch_photos(Path(sys.argv[1]))
