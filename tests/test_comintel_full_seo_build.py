"""Audit the complete assembled public site, not only one example template."""
import collections
import json
import shutil
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
import build_seo_pages as seo

class PageAudit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.descriptions = []
        self.titles = []
        self.in_title = False
        self.h1 = 0
        self.links = []
        self.robots = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
            self.titles.append("")
        if tag == "h1":
            self.h1 += 1
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "meta" and a.get("name", "").lower() == "description":
            self.descriptions.append(a.get("content", ""))
        if tag == "meta" and a.get("name", "").lower() in {"robots", "googlebot"}:
            self.robots.append(a.get("content", "").lower())
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in {"script", "img"} and a.get("src"):
            self.links.append(a["src"])
        if tag == "link" and a.get("rel") == "stylesheet" and a.get("href"):
            self.links.append(a["href"])

    def handle_data(self, data):
        if self.in_title:
            self.titles[-1] += data

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

def audit_site(root):
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urls = [e.text for e in ElementTree.parse(root / "sitemap.xml").iter(ns + "loc")]
    errors = []
    if len(urls) != len(set(urls)):
        errors.append("Duplicate sitemap URLs")
    files = {p.relative_to(root).as_posix() for p in root.rglob("*.html")}
    listed = set()
    titles = collections.defaultdict(list)
    descriptions = collections.defaultdict(list)
    for url in urls:
        if not url or not url.startswith(seo.BASE):
            errors.append(f"Noncanonical sitemap URL: {url}")
            continue
        name = url[len(seo.BASE):] or "index.html"
        listed.add(name)
        if name not in files:
            errors.append(f"Missing sitemap file: {name}")
            continue
        p = PageAudit()
        p.feed((root / name).read_text(encoding="utf-8"))
        if p.canonicals != [url]:
            errors.append(f"{name}: incorrect canonical {p.canonicals}")
        if len(p.titles) != 1 or not p.titles[0].strip():
            errors.append(f"{name}: invalid title")
        else:
            titles[p.titles[0].strip().casefold()].append(name)
        if len(p.descriptions) != 1 or not p.descriptions[0].strip():
            errors.append(f"{name}: missing or repeated meta description")
        else:
            descriptions[p.descriptions[0].strip().casefold()].append(name)
        if p.h1 != 1:
            errors.append(f"{name}: {p.h1} H1 headings")
        if any("noindex" in v for v in p.robots):
            errors.append(f"{name}: sitemap includes noindex page")
        for href in p.links:
            dest = urlsplit(urljoin(url, href))
            if dest.scheme not in {"http", "https"} or dest.hostname != "comintel.ca":
                continue
            relative = unquote(dest.path).lstrip("/")
            if not relative or relative.endswith("/"):
                relative += "index.html"
            if not (root / relative).is_file():
                errors.append(f"{name}: missing local link or asset {href}")
    if files != listed:
        errors.append(f"HTML not represented in sitemap: {sorted(files - listed)}")
    duplicate_titles = [v for v in titles.values() if len(v) > 1]
    duplicate_descriptions = [v for v in descriptions.values() if len(v) > 1]
    return {"sitemap_urls":len(urls), "html_files":len(files),
            "errors":sorted(set(errors)),
            "duplicate_title_groups":duplicate_titles,
            "duplicate_description_groups":duplicate_descriptions}

class TestFullSeoBuild(unittest.TestCase):
    def test_public_boards_have_dated_crawlable_records_without_javascript(self):
        import datetime as dt
        day = dt.date(2026, 12, 9)
        rows = [{"id": f"fixture-{i}", "lane": "commercial_development",
                 "title": f"Notice {i}", "city": "Brampton", "scope": "Scope <script> & details",
                 "source_date": "2026-12-08", "stage": "Open tender",
                 "bid_deadline": "2026-12-20",
                 "source_url": "https://example.org/official"} for i in range(21)]
        lifecycle = dict(rows[0], id="lifecycle", title="Factory milestone", company="Fixture company",
                         stage="Planning", bid_deadline=None)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seo.render_public_boards(root, rows, [lifecycle], day)
            for name in ("index.html", "opportunities.html"):
                markup = (root / name).read_text(encoding="utf-8")
                self.assertIn("20 of 21 selected notices", markup)
                self.assertIn('id="metric-total">21<', markup)
                self.assertIn('id="op-results" class="op-results" aria-live="polite" aria-busy="false">', markup)
                self.assertIn("Scope &lt;script&gt; &amp; details", markup)
                self.assertIn("https://example.org/official", markup)
                self.assertIn(seo.project_path(rows[19]), markup)
                self.assertNotIn(seo.project_path(rows[20]), markup)
                self.assertNotIn("Checking published research", markup)
                self.assertEqual(seo.project_path(lifecycle) in markup, name == "index.html")
            seo.render_public_boards(root, [], [], day)
            self.assertIn("No eligible procurement notices", (root / "index.html").read_text(encoding="utf-8"))
            self.assertIn('id="metric-total">0<', (root / "opportunities.html").read_text(encoding="utf-8"))

    def test_complete_public_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("index.html", "opportunities.html", "styles.css", "premium.css",
                         "app.js", "analytics.js", "opportunities.css", "premium-opportunities.css",
                         "opportunities.js", "robots.txt", "seo.css"):
                shutil.copy2(ROOT / "website" / name, root / name)
            seo.generate(root)
            result = audit_site(root)
            print("SEO build audit:", json.dumps(result, ensure_ascii=False))
            self.assertEqual(result["errors"], [], "\n".join(result["errors"]))
            self.assertEqual(result["sitemap_urls"], result["html_files"])
            self.assertEqual(result["duplicate_title_groups"], [])
            self.assertEqual(result["duplicate_description_groups"], [])

if __name__ == "__main__":
    unittest.main()
