"""Chromium functional acceptance and accessibility diagnostics.

Preview uses actual assembled files at their canonical origin with request interception.
Live mode uses production for same-origin requests. Third-party scripts/maps are
blocked in both modes; timing is diagnostic, not a Lighthouse/Core Web Vitals score.
No emails, actual inquiries, analytics, or other external actions are submitted.
"""
import csv
import io
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright, expect

BASE = "https://comintel.ca"
LIVE = os.environ.get("LIVE_SITE") == "1"
ROOT = Path("_site").resolve()
OUT = Path("visitor-browser-evidence")
OUT.mkdir(exist_ok=True)
report = {"mode": "production" if LIVE else "assembled preview", "browser": "Chromium",
          "limitations": "Third-party requests blocked; preview responses served from disk. Navigation timing is not a Lighthouse score.", "checks": [], "diagnostics": []}


def run_check(name, fn):
    try:
        fn()
        report["checks"].append({"name": name, "status": "passed"})
    except Exception as exc:
        report["checks"].append({"name": name, "status": "failed", "error": str(exc)[:1200]})
        print("FAIL:", name, str(exc)[:500], flush=True)
    finally:
        (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


def route_request(route):
    url = urlsplit(route.request.url)
    if url.hostname != "comintel.ca":
        route.abort()
        return
    if LIVE:
        route.continue_()
        return
    rel = unquote(url.path).lstrip("/") or "index.html"
    path = (ROOT / rel).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        route.fulfill(status=404, body="Not found")
        return
    route.fulfill(status=200, content_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream", path=str(path))


def goto(page, path):
    response = page.goto(BASE + path, wait_until="domcontentloaded", timeout=45000)
    assert response and response.ok, f"Unsuccessful page: {path}"
    expect(page.locator("h1")).to_have_count(1)


def directory(page):
    goto(page, "/project-lifecycles.html")
    expect(page.locator("#lc-display-count")).to_be_visible(timeout=15000)
    expect(page.get_by_role("button", name="Download matching projects (CSV)")).to_be_visible()


def test_home(page):
    goto(page, "/")
    expect(page.locator("h1")).to_contain_text("Find your next business opportunity earlier.")
    expect(page.locator(".approved-brand-image")).to_be_visible()
    expect(page.locator(".approved-brand-image")).to_have_js_property("naturalWidth", 360)
    expect(page.locator("#lc-home-recent")).to_be_visible()
    expect(page.locator(".lc-home-card").first).to_be_visible()
    expect(page.locator(".home-research-stats")).to_have_count(0)
    expect(page.locator("main input[type=search]")).to_have_count(1)
    assert page.locator(".home-supporting details").get_attribute("open") is None
    expect(page.get_by_role("navigation", name="Main navigation").locator("a")).to_have_count(4)
    page.locator("#full-research-query").fill("Algoma")
    page.get_by_role("button", name="Discover opportunities").click()
    expect(page.locator("#lc-search")).to_have_value("Algoma")
    expect(page.locator("#lc-cards .lc-card:visible").first).to_be_visible()


def test_fallback(browser):
    ctx = browser.new_context(java_script_enabled=False, viewport={"width":390,"height":844})
    ctx.route("**/*", route_request)
    page = ctx.new_page()
    try:
        goto(page, "/")
        assert page.locator("[data-initial-research]").count() == 1
        assert 0 < page.locator(".home-initial-card").count() <= 6, "No initial procurement cards"
        assert page.locator(".home-initial-card a[href*='/projects/']").count() >= 1
        assert 0 < page.locator(".lc-home-card").count() <= 6
        assert page.locator(".lc-home-card time").count() == page.locator(".lc-home-card").count()
        assert page.locator(".lc-home-card").first.bounding_box()["y"] < page.viewport_size["height"], "Latest project intelligence must begin above the fold on mobile"
        expect(page.locator(".home-mobile-menu summary")).to_be_visible()
        expect(page.locator(".approved-brand-image")).to_be_visible()
        expect(page.locator(".approved-brand-image")).to_have_js_property("naturalWidth", 360)
        assert page.locator(".approved-brand-image").bounding_box()["width"] <= 210
        expect(page.locator(".home-mobile-links")).not_to_be_visible()
        page.locator(".home-mobile-menu summary").click()
        expect(page.locator(".home-mobile-links")).to_be_visible()
        expect(page.locator(".home-mobile-links a")).to_have_count(4)
        page.locator(".home-mobile-menu summary").click()
        expect(page.locator(".home-mobile-links")).not_to_be_visible()
    finally:
        ctx.close()


def test_filters_and_pagination(page):
    directory(page)
    visible = page.locator("#lc-cards .lc-card:visible")
    total = page.locator("#lc-cards .lc-card:not([hidden])").count()
    assert total > 24, "Fixture requires more than 24 results"
    expect(visible).to_have_count(24)
    page.locator("#lc-load-more").click()
    expect(visible).to_have_count(min(48, total))
    expect(page.locator("#lc-region")).not_to_be_visible()
    page.locator("#lc-advanced summary").click()
    page.locator("#lc-region").select_option(label="Greater Golden Horseshoe")
    assert page.locator("#lc-cards .lc-card:not([hidden])").count() < total
    assert visible.count() > 0
    page.locator("#lc-search").fill("zzzz-no-matching-project-zzzz")
    expect(page.locator("#lc-empty")).to_be_visible()
    page.locator("#lc-reset").click()
    expect(visible).to_have_count(24)


def test_watchlist(page):
    directory(page)
    page.locator("#lc-clear-saved").click()
    page.locator("#lc-cards .lc-card:visible .lc-save-profile").first.click()
    page.locator("#lc-saved-only").check()
    assert page.locator("#lc-cards .lc-card:visible").count() >= 1
    page.reload(wait_until="domcontentloaded")
    expect(page.locator("#lc-watch-status")).to_contain_text("1 saved profiles")
    page.locator("#lc-search").fill("Algoma")
    page.locator("#lc-save-search").click()
    page.locator("#lc-reset").click()
    page.locator("#lc-restore-search").click()
    expect(page.locator("#lc-search")).to_have_value("Algoma")
    page.locator("#lc-clear-saved").click()


def test_csv(page):
    directory(page)
    expected = page.locator('.lc-card[data-kind="published"]:not([hidden])').evaluate_all(
        """cards => cards.filter(c => {try {const u=new URL(c.dataset.href,location.origin);
        return u.origin===location.origin && /^\\/(projects|original-50|detailed-projects)\\/[a-z0-9-]+\\.html$/i.test(u.pathname)}catch(e){return false}}).length""")
    assert expected > 24
    with page.expect_download() as event:
        page.get_by_role("button", name="Download matching projects (CSV)").click()
    download = event.value
    text = Path(download.path()).read_text(encoding="utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert len(rows) == expected + 1, f"CSV rows {len(rows)-1}; expected {expected}"
    assert "Commercial status" in rows[0][6]
    assert all(len(row) == len(rows[0]) for row in rows)
    page.get_by_role("button", name="Show 7-day project briefing").click()
    expect(page.get_by_role("heading", name="Published within the last 7 days", exact=False)).to_be_visible()


def test_sample(page):
    goto(page, "/request-sample.html")
    expect(page.get_by_role("link", name="Open print-ready report")).to_be_visible()
    link = page.get_by_role("link", name="Download CSV for Excel")
    with page.expect_download() as event:
        link.click()
    data = Path(event.value.path()).read_text(encoding="utf-8-sig")
    assert len(list(csv.reader(io.StringIO(data)))) >= 4
    expect(page.locator("#lead-intelligence")).to_be_visible()
    expect(page.locator("#sample-form")).to_contain_text("does not automatically store your address")


def test_unified_navigation(page):
    expected = ["/project-lifecycles.html", "/organizations.html", "/research.html", "/request-sample.html"]
    for path in ("/", "/opportunities.html", "/project-lifecycles.html", "/research.html", "/organizations.html", "/request-sample.html"):
        goto(page, path)
        expect(page.locator(".approved-brand-image")).to_have_js_property("naturalWidth", 360)
        expect(page.locator(".approved-brand-header")).to_have_css("background-color", "rgb(255, 255, 255)")
        targets = page.get_by_role("navigation", name="Main navigation").locator("a").evaluate_all("links => links.map(a=>new URL(a.href).pathname)")
        assert targets == expected, f"Inconsistent primary navigation: {path} {targets}"


def test_opportunity_map_fallback(page):
    goto(page, "/opportunities.html")
    expect(page.locator("#opportunity-map")).to_contain_text("Interactive map unavailable")
    expect(page.locator("#map-status")).to_contain_text("records have usable coordinates")
    expect(page.locator("#map-fit")).to_be_disabled()
    expect(page.locator("#op-results")).to_have_attribute("aria-busy", "false")


def test_company_services(page):
    for path in ("/organizations.html", "/about.html", "/services.html", "/research.html"):
        goto(page, path)
    goto(page, "/organizations.html")
    expect(page.locator("#org-search")).to_be_visible()
    page.locator("#org-search").fill("Algoma")
    assert page.locator(".org-group:visible").count() >= 1
    page.locator("#org-search").fill("zzzz-no-company-zzzz")
    expect(page.locator(".org-group:visible")).to_have_count(0)


def audit_layout(browser, width, height):
    ctx = browser.new_context(viewport={"width":width,"height":height}, device_scale_factor=1)
    ctx.route("**/*", route_request)
    page = ctx.new_page()
    try:
        for path in ("/", "/project-lifecycles.html", "/request-sample.html", "/research.html", "/organizations.html"):
            goto(page, path)
            if path == "/project-lifecycles.html":
                expect(page.locator("#lc-display-count")).to_be_visible()
            page.add_script_tag(path=os.environ["AXE_JS"])
            result = page.evaluate("async () => await axe.run(document, {runOnly: {type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})")
            geometry = page.evaluate("() => ({viewport:innerWidth,scroll:document.documentElement.scrollWidth,body:document.body.scrollWidth})")
            timing = page.evaluate("() => {const n=performance.getEntriesByType('navigation')[0];return n?{domContentLoadedMs:Math.round(n.domContentLoadedEventEnd),responseEndMs:Math.round(n.responseEnd),transferBytes:n.transferSize}:{} }")
            violations = [{"id":v["id"],"impact":v["impact"],"nodes":len(v["nodes"]),"examples":[{"target":n["target"],"failure":n.get("failureSummary","")} for n in v["nodes"][:40]]} for v in result["violations"]]
            report["diagnostics"].append({"page":path,"viewport":width,"geometry":geometry,"timing":timing,"axe":violations})
            print("AUDIT", path, width, json.dumps({"geometry":geometry,"timing":timing,"violations":violations}), flush=True)
            page.screenshot(path=str(OUT / (str(width)+"-"+(path.strip("/").replace(".html","") or "home")+".png")), full_page=False)
    finally:
        ctx.close()


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    report["browser_version"] = browser.version
    context = browser.new_context(viewport={"width":1366,"height":900}, accept_downloads=True)
    context.route("**/*", route_request)
    page = context.new_page()
    page.set_default_timeout(15000)
    for name, check in [
        ("Homepage discovery and metrics", lambda: test_home(page)),
        ("No-JavaScript initial records", lambda: test_fallback(browser)),
        ("Directory filters, reset and incremental display", lambda: test_filters_and_pagination(page)),
        ("Watchlist persistence and saved filters", lambda: test_watchlist(page)),
        ("CSV includes all matching results and briefing renders", lambda: test_csv(page)),
        ("Sample download and inquiry form", lambda: test_sample(page)),
        ("Organization search and services pages", lambda: test_company_services(page)),
        ("Unified primary navigation", lambda: test_unified_navigation(page)),
        ("Opportunity map graceful fallback", lambda: test_opportunity_map_fallback(page)),
        ("Desktop accessibility and viewport diagnostics", lambda: audit_layout(browser,1366,900)),
        ("Mobile accessibility and viewport diagnostics", lambda: audit_layout(browser,390,844)),
    ]:
        run_check(name, check)
    context.close()
    browser.close()

(OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report["checks"], indent=2))
if any(c["status"] == "failed" for c in report["checks"]):
    raise SystemExit(1)
