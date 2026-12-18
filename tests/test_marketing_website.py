"""Static website regression checks: accessible links and honest lead handoff."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import re
import unittest


ROOT = Path(__file__).resolve().parent.parent / "website"
# Same version-pinned map dependency already used by the opportunity monitor.
MAP_ASSETS = {
    "https://unpkg.com/maplibre-gl@5.6.2/dist/maplibre-gl.css",
    "https://unpkg.com/maplibre-gl@5.6.2/dist/maplibre-gl.js",
}


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.anchors = []
        self.assets = []
        self.forms = []
        self.mailto = []
        self.inputs = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "a":
            href = data.get("href", "")
            if href.startswith("#"):
                self.anchors.append(href[1:])
            if href.startswith("mailto:"):
                self.mailto.append(href)
        if tag == "link" and data.get("rel") == "stylesheet":
            self.assets.append(data.get("href"))
        if tag == "script" and data.get("src"):
            self.assets.append(data["src"])
        if tag == "form":
            self.forms.append(data)
        if tag == "input":
            self.inputs.append(data)


class WebsiteTests(unittest.TestCase):
    def test_site_files_exist_and_anchor_navigation_is_valid(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        parser = SiteParser()
        parser.feed(html)
        self.assertIn("main", parser.ids)
        self.assertIn("sample", parser.ids)
        self.assertIn("sample-form", parser.ids)
        self.assertTrue(all(anchor in parser.ids for anchor in parser.anchors))
        for asset in parser.assets:
            parts = urlsplit(asset)
            if parts.scheme or parts.netloc:
                self.assertIn(asset, MAP_ASSETS)
            else:
                self.assertTrue((ROOT / parts.path).is_file(), asset)
        self.assertEqual({a for a in parser.assets if urlsplit(a).netloc}, set())
        self.assertTrue(parser.mailto)
        self.assertTrue(any(f.get("id") == "sample-form" for f in parser.forms))
        self.assertTrue(any(x.get("id") == "lead-email" and
                            x.get("type") == "email" and
                            "required" in x for x in parser.inputs))

    def test_homepage_ai_lifecycle_seo_metadata(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>ComIntel | AI-Powered Ontario Business Development Intelligence</title>", html)
        self.assertIn('rel="canonical" href="https://comintel.ca/"', html)
        self.assertIn('property="og:title" content="ComIntel | AI-Powered Ontario Business Development Intelligence"', html)
        self.assertIn('name="twitter:card" content="summary"', html)
        self.assertIn('"inLanguage":"en-CA"', html)
        self.assertIn('AI-assisted research and source verification', html)

    def test_approved_brand_asset_is_shared(self):
        logo = ROOT / "comintel-logo.webp"
        self.assertTrue(logo.is_file())
        self.assertEqual(logo.read_bytes()[:4], b"RIFF")
        self.assertEqual(logo.read_bytes()[8:12], b"WEBP")
        for name in ("index.html", "opportunities.html", "build_seo_pages.py"):
            markup = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("comintel-logo.webp", markup)
            self.assertIn("approved-brand-image", markup)
            self.assertIn("approved-brand-header", markup)

    def test_homepage_supports_procurement_without_loading_the_board(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        monitor = (ROOT / "opportunities.html").read_text(encoding="utf-8")
        self.assertNotIn('./opportunities.js?', home)
        self.assertNotIn('id="opportunity-map"', home)
        self.assertIn('<!-- INITIAL APPROVED RECORDS -->', home)
        self.assertIn('Published procurement notices</summary>', home)
        self.assertIn('./opportunities.js?', monitor)
        self.assertIn('id="op-results"', monitor)
        self.assertIn('id="opportunity-map"', monitor)
        self.assertLess(home.index('class="hero premium-hero"'), home.index('id="op-results"'))

    def test_global_research_search_is_separate_from_procurement(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        monitor = (ROOT / "opportunities.html").read_text(encoding="utf-8")
        self.assertEqual(home.count('type="search"'), 1)
        self.assertIn('action="./project-lifecycles.html" method="get"', home)
        self.assertIn('name="q"', home)
        self.assertNotIn('id="op-search-input"', home)
        self.assertNotIn('class="home-research-stats"', home)
        self.assertIn("All procurement notices", monitor)
        self.assertIn("All lifecycle research", monitor)
        self.assertIn('href="./project-lifecycles.html?depth=detailed"', monitor)
        self.assertNotIn('>All research <span id="tab-all-count"', monitor)

    def test_no_fake_live_leads_or_success_claim(self):
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("These are research snapshots, not confirmed open orders.", text)
        self.assertNotIn("SIMULATED VIEW", text)
        self.assertNotIn("NOT A REAL PROJECT", text)
        self.assertIn("Source coverage is not uniform", text)
        self.assertIn("does not automatically store your address", text)
        js = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn("mailto:info@comintel.ca", js)
        self.assertIn("nothing has been submitted automatically", js)
        self.assertIn("navigator.clipboard.writeText", js)
        self.assertIn("draft.hidden = false", js)
        self.assertNotIn("fetch(", js)
        self.assertNotIn("localStorage", js)

    def test_sample_intent_requires_valid_prepared_draft(self):
        app = (ROOT / "app.js").read_text(encoding="utf-8")
        analytics = (ROOT / "analytics.js").read_text(encoding="utf-8")
        signal = 'document.dispatchEvent(new Event("comintel:sample-request-intent"))'
        self.assertEqual(app.count(signal), 1)
        self.assertLess(app.index("emailField.checkValidity()"), app.index(signal))
        self.assertLess(app.index("var mailto ="), app.index(signal))
        self.assertLess(app.index(signal), app.index("window.location.href = mailto"))
        self.assertIn('document.addEventListener("comintel:sample-request-intent",function(){event("sample_request_intent");})', analytics)
        self.assertNotIn('closest("#sample")', analytics)
        self.assertIn('if (active && !window["ga-disable-" + id])', analytics)

    def test_responsive_and_accessibility_protections(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertIn('name="viewport"', html)
        self.assertIn('class="skip-link"', html)
        self.assertIn('aria-live="polite"', html)
        self.assertIn("@media(max-width:760px)", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn(":focus-visible", css)

    def test_hero_explains_customer_product_in_plain_language(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("Find your next business opportunity earlier.", html)
        self.assertIn("AI-POWERED BUSINESS DEVELOPMENT INTELLIGENCE", html)
        self.assertLess(html.index('id="lc-home-recent"'), html.index('class="home-supporting"'))
        self.assertIn("For contractors, suppliers, engineering consultants and industrial service providers.", html)
        self.assertIn("Discover who is investing in Ontario, what they may need and when to approach them.", html)
        self.assertIn('id="report"', html)
        self.assertIn("View free sample and CSV downloads", html)
        self.assertIn("not confirmed open orders", html)
        self.assertIn('What products or services do you supply?', html)
        self.assertIn('<details class="home-mobile-menu"><summary>Menu</summary>', html)
        self.assertIn('Discover opportunities</button>', html)

    def test_homepage_examples_are_real_and_source_dated(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        for name in ("Algoma Steel", "Craighurst Crossing", "GFG Resources", "DECEMBER 15, 2026",
                     "Potential CAD 1.7B investment", "Up to CAD 30.85M federal contribution",
                     "CAD 6.5M planned exploration budget", "Original government source", "Original issuer announcement"):
            self.assertIn(name, html)
        for stale in ("NOT A REAL PROJECT", "Illustrative Ontario location", "SIMULATED VIEW", "DEMO FORMAT",
                      "16 municipalities", "RESEARCH WORKSPACE"):
            self.assertNotIn(stale, html)

    def test_simple_navigation_describes_delivery_and_sample(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="#report">What you get', html)
        self.assertIn('href="./services.html">Research services', html)
        self.assertIn('href="./organizations.html">Company intelligence', html)
        self.assertIn('id="solutions"', html)
        self.assertIn('href="./request-sample.html" class="nav-button"', html)
        self.assertIn('id="coverage"', html)
        self.assertIn('id="method"', html)

    def test_mail_client_contact_uses_only_public_business_inbox(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        js = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn("info@comintel.ca", html)
        self.assertIn("info@comintel.ca", js)
        parser = SiteParser()
        parser.feed(html)
        external_scripts = {a for a in parser.assets if urlsplit(a).netloc and urlsplit(a).path.endswith(".js")}
        self.assertEqual(external_scripts, {"https://unpkg.com/maplibre-gl@5.6.2/dist/maplibre-gl.js"})
        self.assertNotIn("gtaradar18@gmail.com", html)
        self.assertNotIn("gtaradar18@gmail.com", js)
        self.assertNotIn("@submit", html)



    def test_archive_keeps_dated_project_urls_without_reopening_expired_bids(self):
        import datetime as dt
        import json
        import sys
        import tempfile
        from unittest.mock import patch
        sys.path.insert(0, str(ROOT))
        try:
            import build_seo_pages as seo
        finally:
            sys.path.remove(str(ROOT))
        fresh = {"id":"fresh", "title":"Fresh research", "city":"Ottawa",
                 "scope":"New facility", "source_date":"2026-12-05",
                 "stage":"Open public tender", "bid_deadline":"2026-12-20", "source_url":"https://example.org/fresh"}
        old = {"id":"old", "title":"Expired research", "city":"Ottawa",
               "scope":"Historical equipment tender", "source_date":"2026-11-20",
               "stage":"Open public prime tender", "bid_deadline":"2026-12-01",
               "source_url":"https://example.org/old"}
        example = dict(old, id="archived-healthcare", city="Vaughan",
                       title="Vaughan hospital project", scope="Hospital mechanical upgrade")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "data").mkdir()
            (root / "data" / "opportunities.json").write_text(
                json.dumps({"records":[fresh,old,example], "minimum_records":50}), encoding="utf-8")
            out = root / "out"
            with patch.object(seo, "ROOT", root), patch.object(seo, "validate_publication"):
                paths = seo.generate(out, dt.date(2026,12,6))
            self.assertIn(seo.project_path(old), paths)
            self.assertIn(seo.project_path(fresh), paths)
            self.assertIn("project-archive.html", paths)
            self.assertIn("project-lifecycles.html", paths)
            self.assertIn("request-sample.html", paths)
            research = (out / "research.html").read_text(encoding="utf-8")
            self.assertIn("<title>Ontario Industrial &amp; Commercial Project Directory | ComIntel</title>", research)
            self.assertIn("Find industrial projects and procurement signals", research)
            self.assertIn("Browse current Ontario opportunities", research)
            self.assertIn("industrial project list", research)
            sample = (out / "request-sample.html").read_text(encoding="utf-8")
            self.assertIn('id="sample-form"', sample)
            self.assertIn('id="request-message"', sample)
            self.assertIn("info@comintel.ca", sample)
            self.assertIn('src="/app.js"', sample)
            self.assertIn('type="submit" disabled', sample)
            lifecycle = (out / "project-lifecycles.html").read_text(encoding="utf-8")
            self.assertNotIn(seo.project_path(old), lifecycle)
            self.assertNotIn(seo.project_path(fresh), lifecycle)
            self.assertIn("Historical research:", (out / seo.project_path(old)).read_text(encoding="utf-8"))
            archive = (out / "project-archive.html").read_text(encoding="utf-8")
            self.assertIn(seo.project_path(old), archive)
            self.assertNotIn(seo.project_path(fresh), archive)
            city = (out / "cities/ottawa.html").read_text(encoding="utf-8")
            self.assertIn(seo.project_path(fresh), city)
            self.assertIn(seo.project_path(old), city.split("Recent project research from the archive")[1])
            for market in ("cities/vaughan.html", "industries/healthcare.html"):
                content = (out / market).read_text(encoding="utf-8")
                current, historical = content.split("<h2>Recent project research from the archive</h2>")
                self.assertNotIn(seo.project_path(example), current)
                self.assertIn(seo.project_path(example), historical)
            self.assertIn(seo.project_path(old), (out / "sitemap.xml").read_text(encoding="utf-8"))


    def test_named_project_search_copy_preserves_canonicals(self):
        import sys
        sys.path.insert(0, str(ROOT))
        try:
            import build_seo_pages as seo
        finally:
            sys.path.remove(str(ROOT))
        # Existing overrides must remain present; new approved SEO targets may extend the mapping.
        self.assertGreaterEqual(len(seo.PROJECT_SEARCH_COPY), 21)
        self.assertIn("industries/roads-bridges.html", seo.PROJECT_SEARCH_COPY)
        for path, (title, description) in seo.PROJECT_SEARCH_COPY.items():
            html = seo.page(path, "Old title", "Old description", "<h1>Source research</h1>", [("", "Home"), (path, "Project")])
            self.assertIn("<title>" + seo.esc(title) + " | ComIntel</title>", html)
            self.assertIn('rel="canonical" href="https://comintel.ca/' + path + '"', html)
            self.assertIn(seo.esc(description), html)
            self.assertIn("<h1>Source research</h1>", html)

    def test_lifecycle_dossiers_show_identity_contacts_and_dated_history(self):
        import sys
        sys.path.insert(0, str(ROOT))
        try:
            import build_seo_pages as seo
        finally:
            sys.path.remove(str(ROOT))
        row = {"id":"infrastructure-ontario:north-york-general-patient-care-tower-selection",
               "company":"North York General / EllisDon", "title":"Patient care tower",
               "city":"Toronto","source_date":"2026-11-30","stage":"Design team selected",
               "scope":"Design and construction planning","source_url":"https://example.org/project",
               "public_contact":"Project manager — business@example.org",
               "contact_source_url":"https://example.org/contact",
               "supplier_follow_up":"Track procurement packages"}
        tender = {**row, "id":"tender","title":"Do not include tender","bid_deadline":"2026-12-20"}
        result = seo.lifecycle_dossiers([row,tender], {row["id"]})
        for expected in ("North York General / EllisDon","business@example.org","2025-01-06",
                         "2026-11-30","Track procurement packages","Contact source"):
            self.assertIn(expected, result)
        self.assertNotIn("Do not include tender",result)
        # Keep the primary card focused on actionable evidence; retain caveats in details.
        card = result.split('<article class="lc-card"', 1)[1].split('</article>', 1)[0]
        visible, details = card.split('<details>', 1)
        self.assertNotIn("Project cost not verified.", visible)
        self.assertIn("Project cost not verified.", details)
        self.assertEqual(card.count("<strong>Next action:</strong>"), 1)
        self.assertIn("Track procurement packages", visible)
        funded = {**row, "procurement_value_status":"Up to CAD 100,000 in announced funding"}
        funded_result = seo.lifecycle_dossiers([funded], {row["id"]})
        funded_card = funded_result.split('<article class="lc-card"', 1)[1].split('</article>', 1)[0]
        funded_visible, funded_details = funded_card.split('<details>', 1)
        self.assertIn("Up to CAD 100,000 in announced funding", funded_visible)
        self.assertIn("Total project cost not verified.", funded_details)
        dossier = {"id":"C101","record_id":row["id"],"lc_id":"LC-233",
                   "title":"Detailed patient care research","sector":"Institutional construction",
                   "summary":"Reviewed scope","markdown":"Specialist equipment keyword",
                   "path":"detailed-projects/c101.html"}
        linked = seo.lifecycle_dossiers([row],{row["id"]},public_ids={row["id"]:"LC-233"},dossiers=[dossier])
        for expected in ('data-detailed="true"', 'data-dossier-id="C101"',
                         'data-dossier-industry="Institutional construction"', 'data-research-record-count="2"',
                         '/detailed-projects/c101.html',
                         '2 published research records · 1 with detailed research · 1 published directory entries'):
            self.assertIn(expected,linked)
        # Search index is normalized, not a verbatim copy of dossier prose.
        import re
        search_index = re.search(r'data-search="([^"]*)"', linked).group(1)
        self.assertTrue({"specialist", "equipment", "keyword"}.issubset(set(search_index.split())))
        self.assertEqual(linked.count('data-kind="published"'),1)
        self.assertIn('<strong>2</strong><span>Published project research records</span>', linked)
        standalone = {k:v for k,v in dossier.items() if k not in ("record_id","lc_id")}
        standalone_result = seo.lifecycle_dossiers([row],{row["id"]},dossiers=[standalone])
        self.assertEqual(standalone_result.count('data-kind="published"'),2)
        self.assertNotIn('data-research-record-count="2"',standalone_result)
        self.assertIn('<strong>2</strong><span>Published project research records</span>', standalone_result)
        script = (ROOT / "lifecycle-dashboard.js").read_text(encoding="utf-8")
        self.assertIn('c.dataset.researchRecordCount==="2" ? 2 : 1',script)

        for feature in ("lc-search","lc-industry","lc-location","lc-stage","lc-sort","lc-map","lc-count","View project profile"):
            self.assertIn(feature,result)
        profile = seo.lifecycle_profile(row,{row["id"]})
        for heading in ("Dated lifecycle timeline","Contact directory","Equipment &amp; awarded packages","Original source documents"):
            self.assertIn(heading,profile)
        self.assertIn("business@example.org",profile)
        self.assertNotIn("business@example.org",seo.lifecycle_profile(row,set()))
        self.assertNotIn("business@example.org",seo.lifecycle_dossiers([row],set()))
        newer = {**row, "id":"newer", "company":"Recent Factory Expansion",
                 "source_date":"2026-12-06", "title":"New equipment milestone"}
        ordered = seo.lifecycle_dossiers([row,newer], {row["id"],newer["id"]})
        self.assertLess(ordered.index("Recent Factory Expansion"),
                        ordered.index("North York General / EllisDon"))
        tracker = {"id":"LC-100","name":"Ferrero","location":"Brantford"}
        mixed = seo.lifecycle_dossiers([row],{row["id"]},tracking=[tracker])
        self.assertIn('data-kind="tracking"',mixed)
        self.assertIn('data-date=""',mixed)
        self.assertIn("Ferrero",mixed)
        self.assertIn("Tracking only",mixed)
        self.assertIn("Brantford",mixed)
        self.assertLess(mixed.index("North York General / EllisDon"),mixed.index("Ferrero"))

    def test_homepage_latest_publication_snapshot_without_javascript(self):
        import datetime as dt
        import sys
        import tempfile
        sys.path.insert(0, str(ROOT))
        try:
            import build_seo_pages as seo
        finally:
            sys.path.remove(str(ROOT))
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            page = out / "index.html"
            page.write_text((ROOT / "index.html").read_text(encoding="utf-8"), encoding="utf-8")
            events = {
                str(i): {"published_at": f"2026-12-{i:02d}T12:00:00Z", "kind": "updated",
                         "company": f"Example project {i:02d}", "href": f"/project-{i}.html",
                         "summary": "Approved milestone"} for i in range(1, 9)}
            seo.render_homepage_snapshot(out, [], [], [], None, dt.date(2026, 12, 8), events)
            html = page.read_text(encoding="utf-8")
            recent = html.split('<section id="lc-home-recent"', 1)[1].split("</section>", 1)[0]
            self.assertNotIn('aria-labelledby="lc-home-title" hidden', recent)
            self.assertEqual(recent.count('class="lc-home-card"'), 6)
            self.assertLess(recent.index("Example project 08"), recent.index("Example project 03"))
            self.assertNotIn("Example project 02", recent)
            self.assertIn("Published 2026-12-08", recent)
            self.assertIn("/project-8.html", recent)
            self.assertNotIn('class="home-research-stats"', html)
            self.assertNotIn("Registered project identities", html)

    def test_full_tracking_register_and_safe_projection(self):
        import sys
        sys.path.insert(0,str(ROOT))
        try:
            import build_seo_pages as seo
        finally:
            sys.path.remove(str(ROOT))
        rows = seo.load_tracking_index(ROOT.parent / "editorial/lifecycle-tracking-index.json")
        self.assertTrue({f"LC-{i:03d}" for i in range(1,230)} <= {r["id"] for r in rows})
        self.assertTrue(all(set(r)=={"id","name","location"} for r in rows))
        rendered = seo.lifecycle_dossiers([],set(),tracking=rows)
        self.assertEqual(rendered.count('data-kind="tracking"'),len(rows))
        self.assertIn("Brentwood Classics",rendered)
        self.assertIn("Ferrero",rendered)
        self.assertIn("Barocco Coffee",rendered)

    def test_persistent_archive_retention_and_revocation(self):
        import datetime as dt
        import json
        import sys
        import tempfile
        from unittest.mock import patch
        sys.path.insert(0, str(ROOT))
        try:
            import project_archive as archive
        finally:
            sys.path.remove(str(ROOT))
        old = {"id":"historic", "source_date":"2026-11-20", "title":"Original"}
        day = dt.date(2026,12,6)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "release1"
            folder.mkdir()
            (folder / "opportunities.json").write_text(json.dumps(
                {"published_on":"2026-11-21", "records":[old]}), encoding="utf-8")
            manifest = {"schema":1, "revoked_record_ids":[], "releases":[
                {"snapshot":"release1", "archive_approved_on":"2026-12-05",
                 "archive_reviewer":"test reviewer",
                 "record_digests":{"historic":archive.record_digest(old)}}]}
            def save():
                (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            save()
            with patch.object(archive, "validate_publication") as validate:
                self.assertEqual(archive.project_rows({"records":[]}, day, root), [old])
                validate.assert_called_with(folder / "opportunities.json", folder)
                current = dict(old, title="Corrected")
                self.assertEqual(archive.project_rows({"records":[current]}, day, root), [current])
                manifest["revoked_record_ids"] = ["historic"]
                save()
                self.assertEqual(archive.project_rows({"records":[]}, day, root), [])
                manifest["revoked_record_ids"] = []
                manifest["releases"][0]["record_digests"]["historic"] = "invalid"
                save()
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    archive.retained_rows(day, root)

if __name__ == "__main__":
    unittest.main()
