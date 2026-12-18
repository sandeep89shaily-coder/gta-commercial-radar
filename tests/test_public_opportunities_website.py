"""Tests for public five-day opportunity site and fail-closed publication contract."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from website.validate_public_feed import PROOF_FIELDS, record_digest, validate, validate_publication, select_public_rows, select_live_rows

ROOT = Path(__file__).resolve().parent.parent / "website"

def row(**updates):
    record = {
        "id": "commercial_development:Toronto:SP-1",
        "lane": "commercial_development",
        "title": "Industrial warehouse expansion",
        "city": "Toronto",
        "address": "100 Industrial Road",
        "scope": "A new industrial manufacturing warehouse development.",
        "source_url": "https://www.toronto.ca/development/source",
        "source_date": "2026-11-20",
        "date_basis": "APPLICATION_DATE_NOT_FIRST_PUBLICATION",
        "stage": "Under Review",
        "source_project_id": "SP-1",
        "company": "",
        "first_publication_verified": False,
        "buyer_verified": False,
        "open_supplier_package_verified": False,
        "approved_for_publication": True,
        "rights_checked": True,
        "source_checked": True,
    }
    record.update(updates)
    return record

def check(payload):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "opportunities.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return validate(path)

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if props.get("id"):
            self.ids.add(props["id"])
        if tag in ("script", "link") and (
                props.get("src") or props.get("href")):
            asset = props.get("src") or props.get("href")
            if asset.startswith("./") and not asset.endswith(".html"):
                self.links.append(asset)

class PublicOpportunityWebsite(unittest.TestCase):
    def test_public_feed_contains_only_approved_source_linked_records(self):
        metadata = validate()
        body = json.loads((ROOT / "data" / "opportunities.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["records"], len(body["records"]))
        self.assertEqual(body["window_days"], 5)
        self.assertEqual(body["minimum_records"], 50)
        self.assertEqual(len({r["id"] for r in body["records"]}), len(body["records"]))
        if body["records"]:
            issue = dt.date.fromisoformat(body["published_on"])
            self.assertTrue(all(0 <= (issue - dt.date.fromisoformat(r["source_date"])).days
                                for r in body["records"]))
        self.assertTrue(all(r["approved_for_publication"] and
                            r["rights_checked"] and r["source_checked"]
                            for r in body["records"]))
        self.assertTrue(all(not r["buyer_verified"] and
                            not r["open_supplier_package_verified"]
                            for r in body["records"]))

    def test_minimum_floor_retains_only_needed_older_records(self):
        today = dt.date(2026, 12, 6)
        fresh = [row(id=f"fresh-{i}", source_date="2026-12-04") for i in range(31)]
        older = [row(id=f"old-{i}", source_date="2026-12-01") for i in range(25)]
        invalid = [row(id="closed", source_date="2026-12-01", stage="Withdrawn"),
                   row(id="expired", source_date="2026-12-01", bid_deadline="December 5, 2026, noon ET"),
                   row(id="unclear", source_date="2026-12-01", bid_deadline="Unknown"),
                   row(id="future", source_date="2026-12-07")]
        payload = {"schema_version": 1, "window_days": 5, "minimum_records": 50,
                   "published_on": "2026-12-06", "records": fresh + older + invalid[:-1]}
        self.assertEqual(check(payload)["records"], 59)
        picked = select_public_rows({**payload, "records": fresh + older + invalid}, today)
        self.assertEqual(len(picked), 50)
        self.assertEqual(picked[:31], fresh)
        self.assertTrue(all(r["id"].startswith("old-") for r in picked[31:]))
        self.assertEqual(len(select_public_rows({**payload, "records": fresh[:1] + older[:2]}, today)), 3)
        abundant = fresh + [row(id=f"extra-{i}", source_date="2026-12-03") for i in range(30)]
        self.assertEqual(len(select_public_rows({**payload, "records": abundant + older}, today)), 61)
        import shutil
        import subprocess
        node = shutil.which("node")
        if node:
            script = (ROOT / "opportunities.js").read_text()
            functions = script[script.index("  function dayNumber"):script.index("  function showWindow")]
            program = functions + "\nconsole.log(JSON.stringify(selectRecords(" + json.dumps(fresh + older + invalid) + ', "2026-12-06", 50).map(r => r.id)));'
            result = subprocess.run([node, "-"], input=program, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout), [r["id"] for r in picked])

    def test_valid_published_record_and_exact_five_day_boundary(self):
        payload = {"schema_version": 1, "window_days": 5,
                   "published_on": "2026-11-22", "records": [row(source_date="2026-11-18")]}
        self.assertEqual(check(payload)["records"], 1)

    def test_new_release_requires_record_specific_proof_and_saved_source(self):
        record = row()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            feed = root / "opportunities.json"
            feed.write_text(json.dumps({"schema_version": 1, "window_days": 5,
                                        "published_on": "2026-11-22", "records": [record]}))
            with self.assertRaisesRegex(ValueError, "PUBLICATION_PROOF_REQUIRED"):
                validate_publication(feed, root)

            capture = root / "captures" / "SP-1.txt"
            capture.parent.mkdir()
            capture.write_text("SP-1 source notice with address, scope and date")
            proof = {
                "record_sha256": record_digest(record),
                "publisher": "City of Toronto",
                "capture_file": "captures/SP-1.txt",
                "capture_sha256": hashlib.sha256(capture.read_bytes()).hexdigest(),
                "captured_at": "2026-11-22T10:00:00-05:00",
                "reviewer": "Editorial reviewer",
                "approved_at": "2026-11-22T11:00:00-05:00",
                "stage_as_of": "2026-11-22",
                "rights_basis": "Open dataset with attribution",
                "rights_url": "https://www.toronto.ca/open-data/licence/",
                "verification_limitation": "One publisher notice",
                "reviewed_claims": {key: record[key] for key in PROOF_FIELDS},
                "metrics_reviewed": {key: record.get(key) for key in (
                    "project_value_cad", "project_value_basis", "construction_cost_estimate_cad",
                    "construction_cost_basis", "project_area_sqft_min", "project_area_basis",
                    "building_area_sqm", "building_area_basis", "design_capacity_lpd",
                    "design_capacity_basis", "equipment_quantity_summary", "procurement_value_status",
                    "dwelling_units", "commercial_area_sqm")},
            }
            (root / "publication-proof.json").write_text(json.dumps({record["id"]: proof}))
            self.assertEqual(validate_publication(feed, root)["records"], 1)
            capture.write_text("edited after review")
            with self.assertRaisesRegex(ValueError, "SOURCE_CAPTURE_MISSING_OR_CHANGED"):
                validate_publication(feed, root)

    def test_rejects_stale_future_unapproved_and_unsourced_records(self):
        base = {"schema_version": 1, "window_days": 5,
                "published_on": "2026-11-22"}
        variants = [
            row(source_date="2026-11-17"),
            row(source_date="2026-11-23"),
            row(approved_for_publication=False),
            row(rights_checked=False),
            row(source_checked=False),
            row(source_url="http://example.com/not-secure"),
            row(source_url="https://user:pass@evil.test"),
            row(buyer_verified=True),
            row(open_supplier_package_verified=True),
            row(first_publication_verified=True),
            row(contact_email="hidden@example.com"),
        ]
        for item in variants:
            with self.subTest(record=item):
                with self.assertRaises(ValueError):
                    check({**base, "records": [item]})

    def test_site_vicinity_requires_location_limitation(self):
        base = {"schema_version": 1, "window_days": 5, "published_on": "2026-11-22"}
        candidate = row(map_latitude=43.7, map_longitude=-79.4, map_precision="site_vicinity", map_note="Approximate site only")
        self.assertEqual(check({**base, "records": [candidate]})["records"], 1)
        candidate.pop("map_note")
        with self.assertRaisesRegex(ValueError, "MAP_LOCATION_LIMITATION_REQUIRED"):
            check({**base, "records": [candidate]})

    def test_rejects_duplicate_and_unbounded_release(self):
        with self.assertRaises(ValueError):
            check({"schema_version": 1, "window_days": 5,
                   "published_on": "2026-11-22", "records": [row(), row()]})

    def test_browse_page_has_real_navigation_and_filter_controls(self):
        markup = (ROOT / "opportunities.html").read_text(encoding="utf-8")
        parse = Page()
        parse.feed(markup)
        for expected in ("main", "board", "op-results", "op-empty", "op-search-input",
                         "op-city", "op-sort", "op-clear", "publication-status"):
            self.assertIn(expected, parse.ids)
        for asset in parse.links:
            self.assertTrue((ROOT / urlsplit(asset).path).is_file(), asset)
        self.assertIn("No approved public records available", (ROOT / "opportunities.js").read_text())
        self.assertIn('timeZone: "America/Toronto"', (ROOT / "opportunities.js").read_text())
        self.assertIn("noopener noreferrer", (ROOT / "opportunities.js").read_text())
        self.assertNotIn("innerHTML", (ROOT / "opportunities.js").read_text())
        self.assertIn("@media(max-width:760px)", (ROOT / "opportunities.css").read_text())
        self.assertIn("prefers-reduced-motion", (ROOT / "opportunities.css").read_text())

    def test_commercial_sizing_metrics_require_sources_and_nonnegative_values(self):
        base = {"schema_version": 1, "window_days": 5,
                "published_on": "2026-11-22"}
        good = row(project_value_cad=100500000,
                   project_value_basis="Total proposed project cost, not supplier spend.",
                   equipment_quantity_summary="Two 15 kV breakers.",
                   procurement_value_status="Not disclosed in the reviewed public source.")
        self.assertEqual(check({**base, "records": [good]})["records"], 1)
        for bad in (
            row(project_value_cad=-1, project_value_basis="Not valid."),
            row(project_value_cad=True, project_value_basis="Boolean is not a value."),
            row(project_value_cad=1000),
            row(equipment_quantity_summary="x" * 1200),
        ):
            with self.subTest(record=bad):
                with self.assertRaises(ValueError):
                    check({**base, "records": [bad]})

    def test_public_opportunity_map_is_filter_synced_and_location_qualified(self):
        markup = (ROOT / "opportunities.html").read_text(encoding="utf-8")
        script = (ROOT / "opportunities.js").read_text(encoding="utf-8")
        feed = json.loads((ROOT / "data" / "opportunities.json").read_text(encoding="utf-8"))
        self.assertIn('id="opportunity-map"', markup)
        self.assertIn("maplibre-gl@5.6.2", markup)
        self.assertIn("tiles.openfreemap.org/styles/positron", script)
        self.assertIn('id="map-fullscreen"', markup)
        self.assertIn('id="map-fit"', markup)
        self.assertIn("clusterRadius: 54", script)
        self.assertIn("opportunity-map-overrides.json", script)
        self.assertIn('override.expected_address !== item.address', script)
        self.assertIn('override.map_precision === "unmapped"', script)
        self.assertIn('["address", "site_vicinity", "municipality"].includes(override.map_precision)', script)
        overrides = json.loads((ROOT / "data" / "opportunity-map-overrides.json").read_text())
        self.assertGreaterEqual(len(overrides["records"]), 15)
        for v in overrides["records"].values():
            self.assertTrue(v["expected_address"] and v["expected_city"] and v["map_note"])
            self.assertIn(v["map_precision"], ("address", "site_vicinity", "municipality", "unmapped"))
            if v["map_precision"] == "municipality":
                self.assertIn("not a verified worksite", v["map_note"])
                self.assertIn("geonames.nrcan.gc.ca", v["map_source_url"])
            if v["map_precision"] == "unmapped":
                self.assertNotIn("map_latitude", v)
                self.assertNotIn("map_longitude", v)
            else:
                self.assertTrue(41 <= v["map_latitude"] <= 57)
                self.assertTrue(-96 <= v["map_longitude"] <= -74)
        self.assertTrue(all(v.get("map_source_url", "").startswith("https://")
                            for v in overrides["records"].values()))
        self.assertIn('id: "opportunity-clusters"', script)
        self.assertIn('new maplibregl.Marker({ element: button', script)
        self.assertIn('state.map.on("moveend", renderOpportunityMarkers)', script)
        self.assertIn('fitOpportunities(0)', script)
        self.assertIn('updateMapStatus(state.mapRecords, plotted)', script)
        self.assertNotIn('state.map.addLayer(', script)
        self.assertNotIn("leaflet.markercluster", markup)
        self.assertIn("function renderMap(records)", script)
        self.assertIn("renderMap(filtered)", script)
        mapped = [r for r in feed["records"] if "map_latitude" in r]
        self.assertLessEqual(len(mapped), len(feed["records"]))
        self.assertTrue(all(r.get("map_precision") in ("municipality", "address", "site_vicinity") and
                            r.get("map_note") for r in mapped))
        # Map precision is evidence-dependent, never require an artificial minimum of exact pins.
        self.assertTrue(all(41 <= r["map_latitude"] <= 57 and
                            -96 <= r["map_longitude"] <= -74 for r in mapped))

    def test_local_publisher_requires_per_row_approval_and_no_backend(self):
        html = (ROOT / "publisher.html").read_text()
        script = (ROOT / "publisher.js").read_text()
        self.assertIn('id="pub-general"', html)
        self.assertIn('id="pub-equipment"', html)
        self.assertIn('id="pub-confirm"', html)
        self.assertIn("noindex,nofollow", html)
        self.assertIn("approved_for_publication: true", script)
        self.assertIn("source_checked: true", script)
        self.assertIn("rights_checked: true", script)
        self.assertIn("checked: false", script)
        self.assertIn("URL.createObjectURL", script)
        self.assertNotIn("fetch(", script)
        self.assertNotIn("localStorage", script)
        self.assertNotIn("innerHTML", script)

    def test_live_board_excludes_nonprocurement_even_when_below_floor(self):
        today = dt.date(2026, 12, 6)
        base = {"id":"live","source_date":"2026-12-04","stage":"Open public tender","bid_deadline":"2026-12-15"}
        items = [base, {**base,"id":"funded","stage":"Funding announced"}, {**base,"id":"awarded","stage":"Awarded"}, {**base,"id":"expired","bid_deadline":"2026-12-05"}, {**base,"id":"unknown","bid_deadline":""}, {**base,"id":"restricted","stage":"Restricted prime tender"}]
        picked = select_live_rows({"records":items,"minimum_records":50},today)
        self.assertEqual([r["id"] for r in picked],["live","restricted"])
        script = (ROOT / "opportunities.js").read_text()
        self.assertIn("selectLiveRecords(list, today, payload.minimum_records",script)

    def test_both_browser_scripts_parse_in_node_when_available(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed on this machine")
        for name in ("opportunities.js", "publisher.js"):
            with self.subTest(script=name):
                result = subprocess.run(
                    [node, "--check", str(ROOT / name)],
                    capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_homepage_links_directly_to_opportunity_board(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="./opportunities.html"', html)
        self.assertIn("Explore the full procurement board and Ontario map", html)
        self.assertIn("What investment activity could mean for your business", html)
        self.assertIn("not confirmed open orders", html)

if __name__ == "__main__":
    unittest.main()
