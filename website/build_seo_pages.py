"""Build crawlable ComIntel public research pages from the approved release only."""
import argparse
import datetime as dt
import hashlib
import html
import json
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo
from xml.etree.ElementTree import Element, SubElement, ElementTree
from validate_public_feed import validate_publication, select_live_rows
from evergreen_guides import GUIDES
from project_archive import project_rows

ROOT = Path(__file__).resolve().parent
BASE = "https://comintel.ca/"
SECTORS = {
    "hvac": ("HVAC and mechanical project leads in Ontario", "Mechanical contractors", "Look for refrigeration, rooftop units, ventilation, boiler and cooling systems in public permits and procurement notices. A listed system may already exist or be installed; verify the work package, design consultant and tender timing before contacting the buyer.", ("hvac", "refrigerat", "boiler", "cooling tower", "make-up-air", "ventilation")),
    "electrical": ("Electrical and standby power project leads in Ontario", "Electrical suppliers and contractors", "Track generator, switchgear, electrical retrofit and transmission signals. Federal solicitations can restrict eligibility to supply-arrangement holders; utility approvals do not establish an open subcontract.", ("generator", "electrical", "circuit breaker", "transmission", "switchgear")),
    "security": ("Security and fire systems project research in Ontario", "Security and fire protection providers", "Use commercial fit-outs, building applications and store openings as research signals. Check whether access control, alarms, fire protection or monitoring are actually in scope; an opening is not proof of a new installation contract.", ("life-safety", "fire protection", "security", "alarm", "access control")),
    "equipment": ("Industrial equipment procurement research in Ontario", "Equipment manufacturers and distributors", "Track public solicitations, industrial approvals and plant investments. Distinguish specified equipment quantities from installed assets and total project budgets from actual purchasing packages.", ("equipment", "generator", "crusher", "robotic", "spectrophotometer", "breaker", "pump", "shelter", "filtration")),
    "construction": ("Commercial construction project leads in Ontario", "General contractors and specialist trades", "Review development applications, renovation permits, site plans and public tenders. A planning or permit record may be on hold or already awarded; confirm project stage and contractor selection.", ("construction", "renovation", "fit-out", "replacement", "rezoning", "development", "building")),
    "water-treatment": ("Water and wastewater equipment project leads in Ontario", "Water-treatment and environmental suppliers", "Track environmental decisions and applications for treatment systems, pumps, stormwater works and filtration. Approval establishes regulatory status, not a purchase order. Review design capacity and verify procurement with the project owner.", ("wastewater", "sewage", "stormwater", "filtration", "water-well", "dewatering")),
}
CITIES = {
    "toronto": ("Toronto", "Commercial fit-outs, office renovations and industrial facilities. Toronto building permit applications can be on hold; review the permit status before treating a project as actionable."),
    "brampton": ("Brampton", "Industrial and commercial development, institutional renovations and logistics-related facilities. Consult municipal application records and confirm actual project scope and buyer."),
    "mississauga": ("Mississauga", "Commercial openings, industrial facilities and building development. An opening announcement may signal ongoing service needs but does not establish unawarded fit-out work."),
    "vaughan": ("Vaughan", "Industrial approvals and mixed-use development applications. Separate a fixed site from a mobile operator's registered location, and distinguish proposals from active construction."),
    "markham": ("Markham", "Industrial buildings, commercial development and infrastructure-related approvals. Check planning and environmental records for the specific facility, project phase and equipment scope."),
    "oakville": ("Oakville", "Retail and commercial redevelopment, industrial projects and institutional work. Confirm tenant possession, opening dates and whether fit-out or maintenance packages are still available."),
    "milton": ("Milton", "Manufacturing, warehouse and industrial development research. Environmental applications may describe equipment that is already installed rather than a future purchase."),
    "ottawa": ("Ottawa", "Federal procurement, utility projects and commercial development. Check eligibility, delivery location and solicitation deadlines; a utility capital budget is not supplier-addressable spend."),
}

def esc(value):
    return html.escape(str(value or ""), quote=True)

def link(path, label):
    return '<a href="' + esc(BASE + path) + '">' + esc(label) + '</a>'

def project_path(row):
    return "projects/" + hashlib.sha256(row["id"].encode()).hexdigest()[:24] + ".html"

def active_rows(feed, today):
    return select_live_rows(feed, today)

def matches(row, terms):
    hay = " ".join(str(row.get(k, "")) for k in ("title", "scope", "equipment_quantity_summary")).lower()
    return any(term in hay for term in terms)

def page(path, title, description, body, crumbs, extra=None):
    data = [{"@context":"https://schema.org","@type":"WebPage","name":title,"description":description,"url":BASE+path,"isPartOf":{"@type":"WebSite","name":"ComIntel","url":BASE}},
            {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":BASE+p} for i,(p,n) in enumerate(crumbs)]}]
    if extra:
        data.append(extra)
    ld = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | ComIntel</title><meta name="description" content="{esc(description)}"><link rel="canonical" href="{esc(BASE+path)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{esc(BASE+path)}"><meta property="og:type" content="website">
<link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/premium.css"><link rel="stylesheet" href="/seo.css">
<script type="application/ld+json">{ld}</script></head><body><a class="skip-link" href="#main">Skip to content</a>
<header class="seo-header"><div class="wrap seo-nav">{link("", "COMINTEL.")}<nav aria-label="Main navigation">{link("opportunities.html","Live opportunities")} {link("project-lifecycles.html","Project lifecycles")} {link("research.html","Industries and cities")} {link("index.html#sample","Request sample")}</nav></div></header>
<main id="main" class="wrap seo-main"><nav class="seo-crumbs" aria-label="Breadcrumb">{" / ".join(link(p,n) for p,n in crumbs[:-1])} / {esc(crumbs[-1][1])}</nav>{body}</main>
<footer class="seo-footer"><div class="wrap">ComIntel · Ontario commercial and industrial research. Public evidence does not guarantee open supplier packages. {link("","Home")} · {link("opportunities.html","Live procurement feed")}</div></footer></body></html>"""

def cards(rows):
    if not rows:
        return "<p>No matching approved record in the current opportunity release. This does not mean there are no projects in this market. Check the live board for new research.</p>"
    return '<div class="seo-grid">' + "".join(f'<article class="seo-card"><p class="seo-eyebrow">{esc(r["city"])} · {esc(r["source_date"])}</p><h3>{link(project_path(r),r["title"])}</h3><p>{esc(r["scope"])}</p><p><strong>Stage:</strong> {esc(r.get("stage"))}</p></article>' for r in rows) + '</div>'

def generate(out, today=None):
    validate_publication()
    today = today or dt.datetime.now(ZoneInfo("America/Toronto")).date()
    feed = json.loads((ROOT/"data/opportunities.json").read_text(encoding="utf-8"))
    rows = active_rows(feed,today)
    active_ids = {r["id"] for r in rows}
    # Only current publication and explicitly approved retained snapshots.
    archive_rows = project_rows(feed, today)
    historical_rows = [r for r in archive_rows if r["id"] not in active_ids]
    out.mkdir(parents=True, exist_ok=True)
    urls = ["", "opportunities.html"]
    def write(path, title, desc, body, crumbs):
        target=out/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(page(path,title,desc,body,crumbs),encoding="utf-8")
        urls.append(path)
    sector_links = "".join("<li>"+link("industries/"+key+".html",v[0])+"</li>" for key,v in SECTORS.items())
    city_links = "".join("<li>"+link("cities/"+key+".html",v[0]+" project research")+"</li>" for key,v in CITIES.items())
    guide_links = "".join("<li>"+link("guides/"+key+".html",v[0])+"</li>" for key,v in GUIDES.items())
    for key,(title,description,sections,sources) in GUIDES.items():
        path="guides/"+key+".html"
        sections_html="".join("<h2>"+esc(heading)+"</h2><p>"+esc(paragraph)+"</p>" for heading,paragraph in sections)
        source_html="".join('<li><a href="'+esc(url)+'" rel="noopener noreferrer">'+esc(label)+'</a></li>' for label,url in sources)
        body='<p class="seo-eyebrow">COMINTEL RESEARCH GUIDE · REVIEWED NOVEMBER 2026</p><h1>'+esc(title)+'</h1><p class="seo-lead">'+esc(description)+'</p>'+sections_html+'<h2>Official references</h2><ul>'+source_html+'</ul><h2>Related research guides</h2><ul class="seo-links">'+guide_links+'</ul><p>'+link("opportunities.html","Browse current Ontario opportunities")+'</p>'
        write(path,title,description,body,[("","Home"),("research.html","Research directory"),(path,title)])
    hub = '<p class="seo-eyebrow">ONTARIO RESEARCH DIRECTORY</p><h1>Commercial and industrial project research by industry and city</h1><p class="seo-lead">Find public development and procurement signals relevant to your trade. Explore the current opportunity release or read how to qualify opportunities in your market.</p><h2>Browse by industry</h2><ul class="seo-links">'+sector_links+'</ul><h2>Browse by city</h2><ul class="seo-links">'+city_links+'</ul><h2>Practical supplier research guides</h2><ul class="seo-links">'+guide_links+'</ul><h2>Current approved project briefs</h2>'+cards(rows)
    hub += '<h2>Historical project research</h2><p>' + link("project-archive.html","Browse the dated project archive") + '</p>'
    write("research.html","Ontario commercial project research directory","Browse source-linked Ontario project research by industry, city and current project.",hub,[("","Home"),("research.html","Research directory")])
    for key,(title,audience,guide,terms) in SECTORS.items():
        path="industries/"+key+".html"
        matched=[r for r in rows if matches(r,terms)]
        body=f'<p class="seo-eyebrow">INDUSTRY RESEARCH</p><h1>{esc(title)}</h1><p class="seo-lead">For {esc(audience.lower())}. {esc(guide)}</p><h2>How to qualify a project</h2><p>Check the original notice, publication date and project stage. Confirm the buyer, procurement route and whether a relevant package remains open. The records below are keyword-matched research signals, not confirmed sales leads.</p><h2>Current matching research</h2>{cards(matched)}<p>{link("opportunities.html","Explore the full opportunity map")} · {link("index.html#sample","Request a sample report")}</p><h2>Research guides</h2><ul class="seo-links">{guide_links}</ul><h2>Explore by city</h2><ul class="seo-links">{city_links}</ul>'
        write(path,title,guide,body,[("","Home"),("research.html","Research directory"),(path,audience)])
    for key,(city,guide) in CITIES.items():
        path="cities/"+key+".html"
        title=city+" commercial and industrial project leads"
        matched=[r for r in rows if r["city"].casefold()==city.casefold()]
        body=f'<p class="seo-eyebrow">ONTARIO MUNICIPAL RESEARCH</p><h1>{esc(title)}</h1><p class="seo-lead">{esc(guide)}</p><h2>What we research in {esc(city)}</h2><p>ComIntel reviews public commercial and industrial records where available, including relevant development, permit, procurement and regulatory notices. Coverage depends on source availability; this is not a comprehensive list of every active project.</p><h2>Current matching research</h2>{cards(matched)}<p>{link("opportunities.html","Explore the full opportunity map")} · {link("index.html#sample","Request a sample report")}</p><h2>Research guides</h2><ul class="seo-links">{guide_links}</ul><h2>Research by trade</h2><ul class="seo-links">{sector_links}</ul>'
        write(path,title,guide,body,[("","Home"),("research.html","Research directory"),(path,city)])
    archive_body = '<p class="seo-eyebrow">DATED ONTARIO RESEARCH</p><h1>Ontario project research archive</h1><p>Historical source-linked records, not a list of open bids or current supplier opportunities. Dates and stages refer to the original research; verify current status before acting.</p><h2>Historical project briefs</h2>' + (cards(historical_rows) if historical_rows else "<p>No historical records currently approved for display.</p>") + '<p>' + link("opportunities.html","Browse current opportunities") + '</p>'
    write("project-archive.html","Ontario project research archive","Historical, source-linked Ontario commercial and industrial project research.",archive_body,[("","Home"),("research.html","Research directory"),("project-archive.html","Project archive")])
    lifecycle_examples = ROOT / "lifecycle_examples.html"
    lifecycle_body = '<p class="seo-eyebrow">ONTARIO INDUSTRIAL &amp; COMMERCIAL INTELLIGENCE</p><h1>Project lifecycles</h1><p class="seo-lead">Follow dated investment announcements, approvals, procurement milestones, awards, construction and maintenance signals. These are approved source-linked briefs, not a claim that every project has a complete lifecycle or an open supplier package.</p><p>' + link("opportunities.html","View active procurement separately") + '</p><h2>Approved project and milestone briefs</h2>' + cards(archive_rows)
    if lifecycle_examples.is_file():
        lifecycle_body += '<h2>Industrial watchlist and sample briefs</h2>' + lifecycle_examples.read_text(encoding="utf-8")
    lifecycle_body += '<p>' + link("project-archive.html","Browse the historical archive") + '</p>'
    write("project-lifecycles.html","Ontario industrial and commercial project lifecycles","Dated investment, development, awards and equipment intelligence across Ontario; separate from live procurement.",lifecycle_body,[("","Home"),("project-lifecycles.html","Project lifecycles")])
    for r in archive_rows:
        path=project_path(r)
        title=r["title"]+" — "+r["city"]
        facts=[("Source date",r["source_date"]),("Stage",r.get("stage")),("Organization mentioned",r.get("company")),("Project address",r.get("address")),("Public contact",r.get("public_contact") if r["id"] in active_ids else None),("Bid deadline",r.get("bid_deadline") if r["id"] in active_ids else None),("Supplier follow-up",r.get("supplier_follow_up") if r["id"] in active_ids else None),("Equipment signal",r.get("equipment_quantity_summary")),("Procurement value",r.get("procurement_value_status"))]
        # Render only source-reviewed release fields, never internal lifecycle guesses.
        for key, basis, label, unit in (
            ("project_value_cad", "project_value_basis", "Reported project value", "CAD"),
            ("construction_cost_estimate_cad", "construction_cost_basis", "Estimated construction cost", "CAD"),
            ("project_area_sqft_min", "project_area_basis", "Reported project area (minimum)", "sq ft"),
            ("building_area_sqm", "building_area_basis", "Reported building area", "m²"),
            ("design_capacity_lpd", "design_capacity_basis", "Reported design capacity", "L/day"),
        ):
            if key in r and r.get(basis):
                facts.append((label, f"{r[key]:,} {unit} — {r[basis]}"))
        facts.append(("Date meaning", r.get("date_basis")))
        dl="".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k,v in facts if v)
        source='<a href="'+esc(r["source_url"])+'" rel="noopener noreferrer">Original public source</a>'
        if r["id"] in active_ids and r.get("contact_source_url"):
            source += ' · <a href="' + esc(r["contact_source_url"]) + '" rel="noopener noreferrer">Public contact source</a>'
        status_notice = "Historical research: this dated project brief is outside the live procurement selection. Its deadline or stage may have changed." if r["id"] not in active_ids else "Current opportunity-board research: verify its original source and current purchasing status."
        body=f'<p class="seo-eyebrow">PUBLIC RESEARCH BRIEF · {esc(r["source_date"])}</p><h1>{esc(title)}</h1><p class="seo-lead">{esc(r["scope"])}</p><p class="seo-notice">{esc(status_notice)} This is a dated research brief, not a confirmed open supplier package. Verify current status with the source before acting.</p><h2>Project information</h2><dl class="seo-facts">{dl}</dl><h2>Evidence and next steps</h2><p>{source}. Buyer authority and unawarded supplier scope are not confirmed unless explicitly supported by the source.</p><p>{link("opportunities.html","View current opportunities")} · {link("research.html","Browse industry and city research")} · {link("project-archive.html","Historical project archive")}</p>'
        write(path,title,r["scope"],body,[("","Home"),("research.html","Research directory"),(path,r["title"])])
    root=Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in urls:
        SubElement(SubElement(root,"url"),"loc").text=BASE+path
    ElementTree(root).write(out/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    print(f"Generated {len(urls)} sitemap URLs, including {len(archive_rows)} approved project briefs ({len(historical_rows)} historical)")
    return urls

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    generate(parser.parse_args().out)
