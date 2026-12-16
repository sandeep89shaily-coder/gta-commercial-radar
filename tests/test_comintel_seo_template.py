"""Regression coverage for the shared public SEO HTML template."""
import importlib
import json
import re
import sys
import unittest
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
seo = importlib.import_module("build_seo_pages")

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.descriptions = []
        self.h1_count = 0
        self.analytics = []
        self.jsonld = []
        self.in_ld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "meta" and a.get("name") == "description":
            self.descriptions.append(a.get("content"))
        if tag == "h1":
            self.h1_count += 1
        if tag == "script" and a.get("src") == "/analytics.js":
            self.analytics.append(a)
        if tag == "script" and a.get("type") == "application/ld+json":
            self.in_ld = True

    def handle_data(self, data):
        if self.in_ld:
            self.jsonld.extend(json.loads(data))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_ld = False

class TestComIntelSeoTemplate(unittest.TestCase):
    def test_shared_template_contract(self):
        path = "industries/example.html"
        result = seo.page(path, "Example title", "Example description",
                          "<h1>Example</h1>",
                          [("", "Home"), ("research.html", "Research"), (path, "Example")])
        parser = PageParser()
        parser.feed(result)
        self.assertEqual(parser.canonicals, [seo.BASE + path])
        self.assertEqual(parser.descriptions, ["Example description"])
        self.assertEqual(parser.h1_count, 1)
        self.assertEqual(len(parser.analytics), 1)
        self.assertIn("defer", parser.analytics[0])
        self.assertNotIn("googletagmanager.com", result)
        schema = {x["@type"]: x for x in parser.jsonld}
        self.assertEqual(schema["WebPage"]["url"], seo.BASE + path)
        crumbs = schema["BreadcrumbList"]["itemListElement"]
        self.assertEqual([x["position"] for x in crumbs], [1, 2, 3])
        self.assertEqual(crumbs[-1]["item"], seo.BASE + path)
        self.assertIn('id="main"', result)

    def test_road_rehabilitation_search_intent(self):
        path = "industries/roads-bridges.html"
        context = seo.specialist_supplier_context("roads-bridges")
        result = seo.page(path, "Original title", "Original description",
                          "<h1>Road projects</h1>" + context,
                          [("", "Home"), ("research.html", "Research"), (path, "Road projects")])
        parser = PageParser()
        parser.feed(result)
        self.assertEqual(parser.canonicals, [seo.BASE + path])
        self.assertEqual(parser.h1_count, 1)
        self.assertIn("Ontario Road Rehabilitation", result)
        self.assertIn("prequalifications", parser.descriptions[0])
        self.assertIn("Road rehabilitation contractors in Ontario", context)
        self.assertIn("not an invitation to bid", context)
        for key in ("watermain-construction", "stormwater-drainage", "construction"):
            self.assertIn(seo.BASE + "industries/" + key + ".html", context)

    def test_robots_sitemap(self):
        content = (ROOT / "website" / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: " + seo.BASE + "sitemap.xml", content)
        self.assertNotIn("Disallow: /\n", content)

if __name__ == "__main__":
    unittest.main()
