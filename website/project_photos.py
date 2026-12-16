"""Curated, commercially reusable facility images; no automatic image discovery."""
import html
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PHOTOS = json.loads((ROOT / "data/project-photos.json").read_text(encoding="utf-8"))
ALIASES = {"lifecycle:LC-168": "C036"}
MAX_BYTES = 500_000


def photo_markup(identity, out):
    item = PHOTOS.get(ALIASES.get(identity, identity))
    if not item or out is None:
        return ""
    path = "project-images/" + item["name"] + ".jpg"
    if not (Path(out) / path).is_file():
        return ""
    e = html.escape
    return ('<figure class="project-photo"><img src="/' + e(path, quote=True)
            + '" alt="' + e(item["caption"], quote=True)
            + '" width="' + str(item.get("width", 960)) + '" height="' + str(item.get("height", 640)) + '" loading="lazy" decoding="async">'
            + '<figcaption>' + e(item["caption"]) + ' · <a href="'
            + e(item["source"], quote=True) + '" rel="noopener noreferrer">'
            + e(item["credit"]) + '</a> · <a href="' + e(item["license"], quote=True)
            + '" rel="noopener noreferrer">' + e(item["license_label"])
            + '</a> · Wikimedia Commons thumbnail (resized).</figcaption></figure>')


def fetch_photos(out):
    """Fetch only editorially selected URLs; missing images must not block publishing."""
    directory = Path(out) / "project-images"
    directory.mkdir(parents=True, exist_ok=True)
    for item in PHOTOS.values():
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
