"""Generate a dated, source-linked sample from explicitly approved public records."""
import csv
import html
from pathlib import Path
from urllib.parse import urlparse

SAMPLE_IDS = ("lifecycle:LC-389", "lifecycle:LC-390", "lifecycle:LC-394")
REPORT = "sample-intelligence-report.html"
CSV = "sample-intelligence-report.csv"


def safe_url(url):
    return url if isinstance(url, str) and urlparse(url).scheme == "https" and urlparse(url).hostname else ""


def financial_context(row):
    parts = []
    val, basis = row.get("project_value_cad"), row.get("project_value_basis")
    if isinstance(val, (int, float)) and not isinstance(val, bool) and val >= 0 and basis:
        parts.append(f"CAD {val:,.0f} — {basis}")
    if row.get("procurement_value_status"):
        parts.append(row["procurement_value_status"])
    return " | ".join(parts) or "No separate financial disclosure verified."


def safe_cell(value):
    text = str(value or "")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r")) else text


def generate_sample(rows, out, profile_path, contact_ids):
    # Select only approved, exact identities from the public current or retained release.
    eligible = {r["id"]: r for r in rows if r.get("approved_for_publication") is True
                and r.get("source_checked") is True and r.get("rights_checked") is True
                and safe_url(r.get("source_url")) and not r.get("bid_deadline")}
    selected = [eligible[rid] for rid in SAMPLE_IDS if rid in eligible]
    if not selected:
        return ""
    output = Path(out)
    output.mkdir(parents=True, exist_ok=True)
    e = html.escape
    def link(url, title):
        return '<a href="' + e(url, quote=True) + '">' + e(title) + '</a>' if safe_url(url) else ""
    def contact(r):
        return r.get("public_contact", "") if r["id"] in contact_ids and safe_url(r.get("contact_source_url")) else ""
    def follow(r):
        return r.get("supplier_follow_up", "") if r["id"] in contact_ids else "Verify the next procurement milestone with the original source."
    def profile(r):
        return "https://comintel.ca/" + profile_path(r)
    sections = []
    for r in selected:
        contact_html = (e(contact(r)) + " · " + link(r["contact_source_url"], "Contact source")) if contact(r) else "No public inquiry route confirmed for this sample."
        sections.append(
            '<section><p class="eyebrow">SOURCE MILESTONE · ' + e(r["source_date"]) + '</p>'
            '<h2>' + e(r["company"]) + '</h2><p class="subtitle">' + e(r["title"]) + ' · ' + e(r["city"]) + ', Ontario</p>'
            '<dl><dt>Documented stage</dt><dd>' + e(r["stage"]) + '</dd>'
            '<dt>Financial context</dt><dd>' + e(financial_context(r)) + '</dd>'
            '<dt>Project scope &amp; supplier signals</dt><dd>' + e(r["scope"]) + '</dd>'
            '<dt>Recommended follow-up</dt><dd>' + e(follow(r)) + '</dd>'
            '<dt>Public inquiry route</dt><dd>' + contact_html + '</dd></dl>'
            '<p class="sources">' + link(r["source_url"], "Original public evidence") + ' · ' + link(profile(r), "Full ComIntel profile") + '</p></section>')
    report = """<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="Complimentary source-dated Ontario industrial, municipal infrastructure and mining intelligence sample with financial context and supplier follow-up."><link rel="canonical" href="https://comintel.ca/sample-intelligence-report.html">
<title>ComIntel | Sample Ontario commercial intelligence report</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#17364a;background:#eef3f4;font:15px/1.6 system-ui,sans-serif}main{max-width:920px;margin:auto;padding:32px 24px}header{background:#102c40;color:#fff;border-radius:12px;padding:24px}h1{font-size:clamp(24px,4vw,36px);line-height:1.2;margin:10px 0}h2{margin:4px 0;color:#102c40;font-size:23px}p{margin:8px 0}section{background:#fff;border:1px solid #dce6e8;border-radius:9px;margin:16px 0;padding:20px;overflow-wrap:anywhere}.eyebrow{font-size:12px;font-weight:700;letter-spacing:.08em;color:#176a58}header .eyebrow{color:#7bdac3}.subtitle{font-weight:600}dl{margin:12px 0}dt{font-weight:700;color:#176a58;margin-top:10px}dd{margin:3px 0 0}.sources{border-top:1px solid #dce6e8;padding-top:10px}a{color:#176a58}header a{color:#a8ead8}footer{font-size:13px} @media print{body{background:#fff;font-size:11pt}main{padding:0;max-width:none}header{background:#fff;color:#102c40;border:1px solid #aebdc5}header .eyebrow,header a{color:#176a58}section{break-inside:avoid;padding:12px}a{text-decoration:underline}}
</style></head><body><main><header><p class="eyebrow">COMINTEL · COMMERCIAL INTELLIGENCE</p>
<h1>Sample Ontario project intelligence report</h1><p>Source-dated examples of industrial, municipal infrastructure and mining research.</p>
<p>These are historical research snapshots, not confirmed open bids or current supplier packages. Investment, funding and procurement values are distinct; never aggregate them as available sales.</p></header>"""
    report += "".join(sections)
    report += '<footer><p>Prepared from approved public research. Verify current status, source documents and purchasing authority before acting.</p><p>Print this page or use your browser’s Save as PDF option. For tailored research, visit <a href="https://comintel.ca/request-sample.html">ComIntel.ca</a> or email <a href="mailto:info@comintel.ca">info@comintel.ca</a>.</p></footer></main></body></html>'
    (output / REPORT).write_text(report, encoding="utf-8")
    with (output / CSV).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Source date", "Organization", "Project", "City", "Recorded stage",
                         "Financial context (not open spend)", "Scope", "Supplier follow-up",
                         "Public inquiry route", "Original source", "Contact source", "ComIntel profile"])
        for r in selected:
            writer.writerow([safe_cell(v) for v in (r["source_date"], r["company"], r["title"], r["city"],
                r["stage"], financial_context(r), r["scope"], follow(r), contact(r), r["source_url"],
                r.get("contact_source_url", "") if contact(r) else "", profile(r))])
    return ('<section class="seo-card"><h2>Free sample intelligence report</h2>'
            '<p>' + str(len(selected)) + ' genuine source-linked project examples. No registration or email required.</p>'
            '<p><a href="/' + REPORT + '">Open print-ready report</a> · '
            '<a href="/' + REPORT + '" download>Download HTML report</a> · '
            '<a href="/' + CSV + '" download>Download CSV for Excel</a></p>'
            '<p class="lc-note">Save as PDF using your browser’s Print command. These are dated research examples, not verified open orders.</p></section>')
