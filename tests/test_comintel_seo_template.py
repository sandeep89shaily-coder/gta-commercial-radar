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

    def test_financial_disclosure_distinguishes_funding_and_project_value(self):
        funding = {"procurement_value_status": "Up to CAD 30,848,956.80 federal contribution; total cost unknown."}
        self.assertIsNone(seo.lifecycle_value(funding)[0])
        markup = seo.lifecycle_financial_display(funding)
        self.assertIn("30,848,956.80", markup)
        self.assertIn("Total project cost not verified", markup)
        self.assertNotIn('class="lc-value"', markup)
        project = {"project_value_cad": 1700000000, "project_value_basis": "Potential investment if sanctioned", "procurement_value_status": "Up to CAD 31.5M federal funding."}
        markup = seo.lifecycle_financial_display(project)
        self.assertIn("1,700,000,000", markup)
        self.assertIn("Potential investment if sanctioned", markup)
        self.assertIn("31.5M", markup)
        self.assertIn("Project cost not verified", seo.lifecycle_financial_display({}))
        self.assertNotIn("Value not disclosed", seo.lifecycle_financial_display({}))

    def test_dec15_publication_ledger_covers_new_approved_lifecycle_releases(self):
        root = ROOT / "website"
        feed = json.loads((root / "data/opportunities.json").read_text(encoding="utf-8"))
        ledger = json.loads((root / "data/lifecycle-publication-events.json").read_text(encoding="utf-8"))
        register = json.loads((ROOT / "editorial/lifecycle-master-register.json").read_text(encoding="utf-8"))
        mapping = register["public_record_crosswalk"]
        recorded = {e["record_id"]: e for e in ledger["events"]}
        required = {f"lifecycle:LC-{n}" for n in range(389, 407)}
        # New, approved lifecycle identities in releases since the Dec 15 cutover
        # must be accompanied by a real editorial publication event.
        for row in seo.lifecycle_items(feed["records"]):
            entry = mapping.get(row["id"], {})
            if (row.get("approved_for_publication") and row.get("first_seen", "") >= "2026-12-15"
                    and entry.get("status") == "new_project_identity"):
                required.add(row["id"])
        self.assertFalse(required - recorded.keys(), sorted(required - recorded.keys()))
        for rid in required:
            self.assertEqual(recorded[rid]["project_id"], mapping[rid]["project_id"])

    def test_supplier_topic_navigation(self):
        self.assertEqual(seo.supplier_tags("No relevant equipment described"), [])
        tags = seo.supplier_tags("Existing pumps, valves, switchgear and a CNC machining line")
        for topic in ("Pumps & fluid systems", "Electrical & power systems", "Machining & fabrication"):
            self.assertIn(topic, tags)
        self.assertNotIn("Fire & security systems", tags)
        self.assertIn("Topics mentioned in research", seo.supplier_tag_markup(tags))
        self.assertEqual(seo.supplier_status({"stage": "Contract awarded"}), "Award mentioned — verify scope")
        self.assertEqual(seo.supplier_status({"stage": "Planning"}), "Early-stage research")
        self.assertEqual(seo.supplier_status({"stage": "Operational"}), "Monitor / verify purchasing")

    def test_commercial_profile_prioritizes_action_and_publication_date(self):
        row = {"id":"test", "title":"Pump station project", "company":"Example owner",
               "city":"Ottawa", "stage":"Planning", "source_date":"2026-12-10",
               "scope":"New pumping station under design.", "source_url":"https://example.org/project",
               "procurement_value_status":"CAD 2M funding; not a project budget.",
               "public_contact":"private@example.org", "contact_source_url":"https://example.org/contact",
               "supplier_follow_up":"Verify pump duty and procurement schedule."}
        event = {"published_at":"2026-12-16T01:00:00Z", "summary":"New planning brief"}
        markup = seo.lifecycle_profile(row, set(), event)
        self.assertLess(markup.index("Commercial intelligence at a glance"), markup.index("Dated lifecycle timeline"))
        self.assertLess(markup.index("Recommended supplier follow-up"), markup.index("Project overview"))
        self.assertIn("Pumps &amp; fluid systems", markup)
        self.assertIn("CAD 2M funding", markup)
        self.assertIn("2026-12-15</time>", markup)
        self.assertEqual(markup.count("What changed"), 1)
        self.assertNotIn("private@example.org", markup)
        self.assertIn('/request-sample.html', markup)
        self.assertIn("Original source documents", markup)

    def test_robots_sitemap(self):
        content = (ROOT / "website" / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: " + seo.BASE + "sitemap.xml", content)
        self.assertNotIn("Disallow: /\n", content)

if __name__ == "__main__":
    unittest.main()
