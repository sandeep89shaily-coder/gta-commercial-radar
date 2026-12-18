"""Build crawlable ComIntel public research pages from the approved release only."""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo
from xml.etree.ElementTree import Element, SubElement, ElementTree
from validate_public_feed import validate_publication, select_live_rows
from evergreen_guides import GUIDES
from sample_intelligence import generate_sample
from project_photos import photo_markup, write_photo_map
from project_archive import project_rows
from detailed_dossiers import compact_search_text, load_dossiers, render_profile, render_card, load_existing_updates, sections as dossier_sections, render_lines as dossier_render_lines

ROOT = Path(__file__).resolve().parent
BASE = "https://comintel.ca/"
SECTORS = {
    "nuclear": ("Ontario nuclear construction and refurbishment projects", "Nuclear-qualified contractors and equipment manufacturers", "Compare reactor construction, refurbishment milestones and manufacturing qualification. Check the contracting organization, applicable nuclear quality requirements and whether the package is awarded before approaching buyers.", ("nuclear", "ap1000")),
    "solar": ("Ontario solar and agrivoltaic development projects", "Solar EPC contractors and equipment suppliers", "Compare generation developments and agrivoltaic proposals. A power contract or regulatory filing is not a construction award; verify permits, grid connection, EPC selection and delivery scope.", ("solar project", "solar farm", "agrivoltaic", "solar generation", "solar facility", "carbonfree", "solar photovoltaic")),
    "transmission": ("Ontario electricity transmission line and station projects", "Transmission contractors and high-voltage suppliers", "Review line routing, station scope and dated development milestones. Confirm utility procurement qualification and distinguish planned routes from awarded construction packages.", ("transmission line", "transmission station", "power line", "intertie")),
    "metal-fabrication": ("Ontario metal fabrication and steel processing investments", "Fabricators, welding equipment and forming machinery suppliers", "Compare documented steel processing, cutting, forming and fabrication capacity investments. Verify machine specifications, commissioning status and whether equipment has already been purchased.", ("metal fabrication", "steel fabrication", "laser cutting", "sheet metal", "steel processing", "welding")),
    "precision-machining": ("Ontario precision machining and CNC equipment projects", "Machine tool, tooling and metrology suppliers", "Review machining expansions and manufacturing modernization. Identify the actual process, machine specifications and quality requirements; a funded investment does not establish an unplaced machine order.", ("precision machining", "cnc machin", "machining equipment", "machining centre", "machining center")),
    "rail-transit": ("Ontario rail transit and subway construction projects", "Transit systems, civil and rail equipment suppliers", "Distinguish route planning, station construction, rail systems packages and awarded contracts. Check procurement authority, consortium membership and qualification criteria before pursuing a package.", ("subway", "light rail", " lrt ", "rail and systems", "railway")),
    "stormwater-drainage": ("Ontario stormwater and drainage infrastructure projects", "Drainage, civil and environmental contractors", "Compare culverts, stormwater ponds, industrial runoff controls and site drainage. Check whether the source describes a permit, design assignment, qualification or active tender.", ("stormwater", "storm water", "drainage", "culvert")),
    "battery-storage": ("Ontario battery energy storage system projects", "Energy storage integrators and electrical suppliers", "Track grid-scale storage facilities rather than battery cell factories. Verify project capacity, grid connection, fire protection, equipment procurement and construction status against the original source.", ("battery energy storage", "battery storage", " bess", "power reserve", "simcoe battery project")),
    "roads-bridges": ("Ontario road construction and bridge rehabilitation projects", "Civil, paving and bridge contractors", "Review roadway reconstruction, bridge rehabilitation and transportation contractor qualifications. Confirm project limits, eligibility, tender deadline and whether the notice is a qualification rather than a price request.", ("bridge rehabilitation", "road reconstruction", "highway 7", "road works", "road widening", "new road plus")),
    "watermain-construction": ("Ontario watermain construction and rehabilitation projects", "Underground utility contractors", "Compare tunnelling, ductile-iron rehabilitation, flushing infrastructure and well connections. Review the project limits, pipe specifications and eligibility in the original notice.", ("watermain", "water main")),
    "factory-automation": ("Ontario factory automation and robotics projects", "Controls integrators and machinery suppliers", "Find production lines, robotic machining and factory controls investments. Check whether the equipment has been specified, funded, ordered or installed before approaching the facility.", ("industrial automation", "factory automation", "manufacturing automation", "production automation", "robotic", "automated production")),
    "standby-power": ("Ontario standby generator and backup power projects", "Generator service companies and electrical contractors", "Compare facility generator upgrades with maintenance and inspection contracts. Check the issuer notice for installation scope, service term, bid security and eligibility.", ("standby generator", "emergency generator", "backup power", "standby power")),
    "pumping-stations": ("Ontario pumping station construction and upgrades", "Pump, controls and civil contractors", "Find station replacements and upgrades. Read each scope for pump duty, bypass pumping, standby power, engineering assignments and bid eligibility.", ("pump station", "pumping station", "booster station", "lift station")),
    "hvac": ("HVAC and mechanical project leads in Ontario", "Mechanical contractors", "Look for refrigeration, rooftop units, ventilation, boiler and cooling systems in public permits and procurement notices. A listed system may already exist or be installed; verify the work package, design consultant and tender timing before contacting the buyer.", ("hvac", "refrigerat", "boiler", "cooling tower", "make-up-air", "ventilation")),
    "electrical": ("Electrical and standby power project leads in Ontario", "Electrical suppliers and contractors", "Track generator, switchgear, electrical retrofit and transmission signals. Federal solicitations can restrict eligibility to supply-arrangement holders; utility approvals do not establish an open subcontract.", ("generator", "electrical", "circuit breaker", "transmission", "switchgear")),
    "security": ("Security and fire systems project research in Ontario", "Security and fire protection providers", "Use commercial fit-outs, building applications and store openings as research signals. Check whether access control, alarms, fire protection or monitoring are actually in scope; an opening is not proof of a new installation contract.", ("life-safety", "fire protection", "security", "alarm", "access control")),
    "equipment": ("Industrial equipment procurement research in Ontario", "Equipment manufacturers and distributors", "Track public solicitations, industrial approvals and plant investments. Distinguish specified equipment quantities from installed assets and total project budgets from actual purchasing packages.", ("equipment", "generator", "crusher", "robotic", "spectrophotometer", "breaker", "pump", "shelter", "filtration")),
    "construction": ("Commercial construction project leads in Ontario", "General contractors and specialist trades", "Review development applications, renovation permits, site plans and public tenders. A planning or permit record may be on hold or already awarded; confirm project stage and contractor selection.", ("construction", "renovation", "fit-out", "replacement", "rezoning", "development", "building")),
    "water-treatment": ("Water and wastewater equipment project leads in Ontario", "Water-treatment and environmental suppliers", "Track environmental decisions and applications for treatment systems, pumps, stormwater works and filtration. Approval establishes regulatory status, not a purchase order. Review design capacity and verify procurement with the project owner.", ("wastewater", "sewage", "stormwater", "filtration", "water-well", "dewatering")),
    "manufacturing": ("Manufacturing and factory expansion projects in Ontario", "Industrial suppliers", "Explore Ontario factory expansions, production-line modernization and industrial equipment investments. Compare installation status, purchasing authority and documented project milestones.", ("manufactur", "factory", "production line", "plant expansion")),
    "automotive": ("Automotive and EV manufacturing projects in Ontario", "Automotive suppliers", "Review Ontario vehicle assembly, EV and automotive component investments. Check facility expansion, tooling and production milestones before pursuing supplier packages.", ("automotive", "battery", "electric vehicle", "vehicle assembly")),
    "food-processing": ("Food processing and packaging projects in Ontario", "Food industry suppliers", "Explore Ontario food manufacturing, dairy processing and packaging investments. Verify processing capacity, equipment scope and procurement stage from dated sources.", ("food processing", "food manufacturing", "packaging", "dairy", "meat processing")),
    "energy": ("Energy and utility infrastructure projects in Ontario", "Energy equipment suppliers", "Review Ontario energy infrastructure, generation, substations and utility investments. Compare documented development, licensing and procurement milestones.", ("nuclear", "hydroelectric", "substation", "transmission", "power generation")),
    "healthcare": ("Hospital and healthcare infrastructure projects in Ontario", "Healthcare facility suppliers", "Explore Ontario hospital redevelopments, healthcare facilities and clinical infrastructure. Distinguish planning, consultant selection, construction awards and supplier packages.", ("hospital", "healthcare", "health care", "medical centre")),
    "mining": ("Ontario mining, quarry and mineral processing projects", "Mining and aggregate equipment suppliers", "Track Ontario mine development, mineral exploration, quarry permits, processing equipment and water-management milestones. Check original evidence and purchasing status before pursuing supplier work.", ("mining", "mine ", "mineral processing", "ore processing")),
}
CITIES = {
    "newmarket": ("Newmarket", "Compare the regional vaccine depot expansion tender and Southlake Phase 1 hospital planning. Distinguish an active procurement from functional planning; consult the original notices for requirements and status."),
    "aurora": ("Aurora", "Explore pharmaceutical site modernization and lightweight automotive materials development. The documented investments do not establish specific outstanding machine or utility packages."),
    "orillia": ("Orillia", "Follow planning for the new Soldiers’ Memorial Hospital and the Ontario Provincial Police Academy. Compare documented planning and consultant procurement milestones with the main construction contract status."),
    "niagara-falls": ("Niagara Falls", "Review the Bridge Street and Erie Avenue multimodal hub and road works qualification. Verify which road segments and facilities are included and whether a later construction tender has been issued."),
    "st-catharines": ("St. Catharines", "Follow the Hotel Dieu Shaver rehabilitation hospital expansion, including functional programming and the documented planning submission. Check the original project sources for procurement milestones."),
    "thunder-bay": ("Thunder Bay", "Review the Central Avenue Development Lands Phase II infrastructure tender, including road, water, sanitary and storm works. Check the issuer’s current deadline, eligibility and tender document access."),
    "windsor": ("Windsor", "Explore the Keith Intertie electrical upgrade and the diagnostic, treatment and inpatient packages for the Fancsy hospital. The hospital blocks have separate project briefs."),
    "st-thomas": ("St. Thomas", "Follow construction milestones at the battery gigafactory, the Via TWO synthetic graphite facility and the OPP complex. Each brief identifies the documented stage and the organization involved."),
    "richmond-hill": ("Richmond Hill", "Compare watermain rehabilitation at Elgin Mills, combined road and culvert work near Enford, and development at Barker Business Park. Check qualification requirements on each tender."),
    "sault-ste-marie": ("Sault Ste. Marie", "Follow steel pipe modernization, multimodal port and industrial park development, and the North Shore Link transmission project. See each brief for the facility and latest documented milestone."),
    "kingston": ("Kingston", "Explore the Sensient colourants facility application, asphalt plant stormwater works and planning for Kingston General Hospital. The dated records distinguish regulatory review from construction procurement."),
    "peterborough": ("Peterborough", "Compare equipment and capacity projects at Merit Precision, Kawartha Metals and Grayler Metals. The briefs describe the production process and the evidence for each investment."),
    "brantford": ("Brantford", "Explore food manufacturing expansion at Ferrero, coating and production upgrades at a closures plant, and the new Lansdowne Children’s Centre. Check individual briefs for equipment scope and procurement status."),
    "pickering": ("Pickering", "Follow the Pickering nuclear refurbishment alongside metal fabrication projects at APS Metal Industries and Nelson Industrial. Each record identifies the project stage and the source for its equipment scope."),
    "toronto": ("Toronto", "Commercial fit-outs, office renovations and industrial facilities. Toronto building permit applications can be on hold; review the permit status before treating a project as actionable."),
    "brampton": ("Brampton", "Industrial and commercial development, institutional renovations and logistics-related facilities. Consult municipal application records and confirm actual project scope and buyer."),
    "mississauga": ("Mississauga", "Commercial openings, industrial facilities and building development. An opening announcement may signal ongoing service needs but does not establish unawarded fit-out work."),
    "vaughan": ("Vaughan", "Industrial approvals and mixed-use development applications. Separate a fixed site from a mobile operator's registered location, and distinguish proposals from active construction."),
    "markham": ("Markham", "Industrial buildings, commercial development and infrastructure-related approvals. Check planning and environmental records for the specific facility, project phase and equipment scope."),
    "oakville": ("Oakville", "Retail and commercial redevelopment, industrial projects and institutional work. Confirm tenant possession, opening dates and whether fit-out or maintenance packages are still available."),
    "milton": ("Milton", "Manufacturing, warehouse and industrial development research. Environmental applications may describe equipment that is already installed rather than a future purchase."),
    "ottawa": ("Ottawa", "Federal procurement, utility projects and commercial development. Check eligibility, delivery location and solicitation deadlines; a utility capital budget is not supplier-addressable spend."),
    "hamilton": ("Hamilton", "Explore documented commercial and industrial projects in Hamilton. Verify project stage, original source and supplier requirements before acting."),
    "london": ("London", "Explore documented commercial and industrial projects in London. Verify project stage, original source and supplier requirements before acting."),
    "guelph": ("Guelph", "Explore documented commercial and industrial projects in Guelph. Verify project stage, original source and supplier requirements before acting."),
    "cambridge": ("Cambridge", "Explore documented commercial and industrial projects in Cambridge. Verify project stage, original source and supplier requirements before acting."),
    "kitchener": ("Kitchener", "Explore documented commercial and industrial projects in Kitchener. Verify project stage, original source and supplier requirements before acting."),
    "waterloo": ("Waterloo", "Explore documented commercial and industrial projects in Waterloo. Verify project stage, original source and supplier requirements before acting."),
    "burlington": ("Burlington", "Explore documented commercial and industrial projects in Burlington. Verify project stage, original source and supplier requirements before acting."),
    "oshawa": ("Oshawa", "Explore documented commercial and industrial projects in Oshawa. Verify project stage, original source and supplier requirements before acting."),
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

# Search Console query-to-page mapping for exact existing approved profiles.
# Keep canonical paths and source-reviewed page bodies unchanged.
PROJECT_SEARCH_COPY = {
    "projects/e311ac38d797b4e2abf95481.html": (
        "Piston Automotive Mississauga Manufacturing Facility",
        "Source-linked research on Piston Automotive's first Canadian facility in Mississauga, its reported investment, equipment scope and supplier status."),
    "projects/fbcff6d3277eb976a6ae3e3b.html": (
        "Piston Automotive Canada Facility — Supplier Research",
        "Review the Mississauga facility's supplier onboarding route, robotics and tooling signals. Current equipment orders and sourcing status require verification."),
    "projects/30199f2b529fba050c1e0876.html": (
        "SickKids Project Horizon — Ambulatory Care Tower, Toronto",
        "Follow SickKids Project Horizon, the Toronto ambulatory care tower, its planning milestones, consultant procurement and future construction tracking."),
    "projects/9f760a0d29db1b2b90bf50a6.html": (
        "Metrolinx Yonge North Subway Extension — Procurement Pipeline",
        "Track source-linked Yonge North Subway Extension procurement milestones, station and rail systems packages and supplier research. Verify current tender status."),
    "projects/c277790db27d7e21786390ed.html": (
        "Daybar Industries Brampton — Steel Door Manufacturing Expansion",
        "Review Daybar Industries' Brampton manufacturing modernization, reported funding and steel door and frame capacity plans. Equipment orders remain unverified."),
    "projects/d6435a7cb54ee14ff50a1046.html": (
        "Asahi Kasei Battery Separator Plant — 5088 Highway 140, Port Colborne",
        "Track the Port Colborne battery separator facility at 5088 Highway 140, construction milestones and proposed wastewater works. Verify supplier package status."),
    "cities/thunder-bay.html": (
        "Thunder Bay Bids and Tenders — Construction & Industrial Projects",
        "Browse selected Thunder Bay municipal tenders, infrastructure and industrial project research. Check original issuer notices for deadlines and eligibility."),
    "industries/roads-bridges.html": (
        "Ontario Road Rehabilitation & Bridge Construction Tenders",
        "Research Ontario road rehabilitation, paving and bridge projects for contractors. Compare dated tenders, prequalifications and awarded work; verify issuer status."),
    "industries/battery-storage.html": (
        "Ontario Battery Storage Projects — Grid-Scale BESS Research",
        "Track Ontario battery energy storage projects, documented capacity, grid connections and construction milestones. Supplier awards and open bids require verification."),
    "projects/af8a582fca96ac8e35144153.html": (
        "Trillium Guideway Partners — Ontario Line Contract Award",
        "Ontario Line elevated guideway and stations: Trillium Guideway Partners, Acciona, Amico and WSP. Review awarded scope and downstream procurement status."),
    "projects/7b32e9c4cec05f8383c260a9.html": (
        "Vianode Via TWO — St. Thomas Synthetic Graphite Plant",
        "Follow Vianode Via TWO in St. Thomas, phased graphite production capacity and documented construction milestones. Supplier packages require verification."),
    "projects/ce5e4fad537bfe1144b45740.html": (
        "Hitachi Construction Truck Manufacturing — Guelph Fleet Project",
        "Explore Hitachi Guelph haul-truck manufacturing for the Troilus fleet, documented production scope and equipment sourcing. No building expansion confirmed."),
    "projects/95ba6c44eecdc0d07d63f99e.html": (
        "Hydro One Waasigan Transmission Line — Phase 1",
        "Follow Waasigan Phase 1 energization and First Nations equity participation in Northwestern Ontario. Later construction and supplier scope require verification."),
    "projects/a26cb2f6b085a3d06f3487e9.html": (
        "NCC Ottawa Bridge Rehabilitation — Contractor Prequalification",
        "Review National Capital Commission qualification for two Ottawa bridges, original solicitation and eligibility. This is not a construction contract award."),
    "projects/72ca39868da16d2ccfdc481b.html": (
        "Hamilton LRT Package 2 — Stops, Rail and Systems",
        "Track Hamilton LRT Package 2 planning, stations, rail and systems. Distinguish future procurement from the separately awarded civil and utility package."),
    "projects/f5adaddd4279e40dee210075.html": (
        "Twin Equipment Ottawa — Manufacturing Expansion and Acquisition",
        "Review Twin Equipment's Ottawa facility investment and Clearspring acquisition. Equipment orders and expansion installation schedule remain unconfirmed."),
    "projects/f85499744de629e855ed6f8e.html": (
        "BWXT Cambridge Nuclear Manufacturing Expansion",
        "Follow BWXT's completed Cambridge expansion, Pickering steam generator work and AP1000 qualification. No new supplier package has been verified."),
    "projects/4d6f83c56a05ab34839eb742.html": (
        "Castlebrook Fan-Coil Replacement — Peel Region Tender",
        "Review the Castlebrook apartment fan-coil replacement solicitation in Mississauga. Confirm quantities, eligibility and current deadline at the issuer portal."),
    "projects/c947812d954c778fc52f660c.html": (
        "Milhaus SRG — 5180 Ninth Line Mississauga Rental Development",
        "Follow the announced Mississauga rental development at 5180 Ninth Line, planned construction and potential trade relevance. Verify actual tender status."),
    "projects/e505035d4485aa2f47a64089.html": (
        "Galt Wastewater Treatment Plant — Primary Clarifier Supply RFP",
        "Cambridge Galt wastewater treatment plant Contract 3: primary clarifier mechanisms supply, Region of Waterloo RFP P2026-24. Check issuer for current requirements."),
    "projects/29b5408cf9790e5553396cb6.html": (
        "Dunns Valley Solar — Neoen 200 MW Ontario Project",
        "Follow Dunns Valley Solar in Algoma District: 200 MW contracted capacity, proposed 253 MWp design and community consultation. EPC awards remain unverified."),
}


def page(path, title, description, body, crumbs, extra=None):
    title, description = PROJECT_SEARCH_COPY.get(path, (title, description))
    data = [{"@context":"https://schema.org","@type":"WebPage","name":title,"description":description,"url":BASE+path,"isPartOf":{"@type":"WebSite","name":"ComIntel","url":BASE}},
            {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":BASE+p} for i,(p,n) in enumerate(crumbs)]}]
    if extra:
        data.append(extra)
    ld = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    briefing_assets = '<link rel="stylesheet" href="/research-briefing.css"><script defer src="/research-briefing.js"></script>' if path == "project-lifecycles.html" else ""
    nav_items = (("project-lifecycles.html", "Business intelligence"), ("organizations.html", "Company intelligence"), ("research.html", "Markets & industries"), ("request-sample.html", "Request intelligence"))
    nav_html = " ".join('<a href="' + esc(BASE + target) + '"' + (' aria-current="page"' if path == target else "") + '>' + esc(label) + "</a>" for target, label in nav_items)
    return f"""<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | ComIntel</title><meta name="description" content="{esc(description)}"><link rel="canonical" href="{esc(BASE+path)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{esc(BASE+path)}"><meta property="og:type" content="website">
<link rel="stylesheet" href="/styles.css"><link rel="stylesheet" href="/premium.css?v=20261216-approved-brand"><link rel="stylesheet" href="/seo.css">
<script type="application/ld+json">{ld}</script><script src="/analytics.js" defer></script>{briefing_assets}</head><body><a class="skip-link" href="#main">Skip to content</a>
<header class="seo-header approved-brand-header"><div class="wrap seo-nav"><a href="/" aria-label="ComIntel homepage"><img class="approved-brand-image" src="/comintel-logo.webp" width="360" height="120" alt="ComIntel — Commercial Intelligence. Ontario Projects, Opportunities, Market Insights." fetchpriority="high"></a><nav aria-label="Main navigation">{nav_html}</nav></div></header>
<main id="main" class="wrap seo-main"><nav class="seo-crumbs" aria-label="Breadcrumb">{" / ".join(link(p,n) for p,n in crumbs[:-1])} / {esc(crumbs[-1][1])}</nav>{body}</main>
<footer class="seo-footer"><div class="wrap">ComIntel · Ontario commercial and industrial research. Public evidence does not guarantee open supplier packages. {link("","Home")} · {link("opportunities.html","Live procurement feed")} · {link("about.html","About ComIntel")} · {link("services.html","Research services")}</div></footer></body></html>"""

def cards(rows):
    if not rows:
        return "<p>No matching approved record in the current opportunity release. This does not mean there are no projects in this market. Check the live board for new research.</p>"
    return '<div class="seo-grid">' + "".join(f'<article class="seo-card"><p class="seo-eyebrow">{esc(r["city"])} · {esc(r["source_date"])}</p><h3>{link(project_path(r),r["title"])}</h3><p>{esc(r["scope"])}</p><p><strong>Stage:</strong> {esc(r.get("stage"))}</p></article>' for r in rows) + '</div>'

def directory_cards(rows, trade=False):
    items = []
    for r in rows:
        detail = r.get("equipment_quantity_summary") if trade else r.get("address")
        items.append(
            '<article class="seo-card"><h3>' + link(project_path(r), r["title"]) + '</h3>'
            + '<p>' + esc(r["city"]) + ' · ' + esc(r["source_date"]) + '</p>'
            + ('<p>' + esc(detail) + '</p>' if detail else '')
            + '<p>' + esc(r["scope"]) + '</p><p><strong>Stage at source date</strong> · '
            + esc(r.get("stage")) + '</p></article>'
        )
    return '<div class="seo-grid">' + "".join(items) + '</div>'


def mining_category(row):
    """Classify source-reviewed research by documented scope, not sales potential."""
    title = str(row.get("title") or "").casefold()
    scope = str(row.get("scope") or "").casefold()
    # A municipal purchase of aggregate or an asphalt plant is not a quarry project.
    if re.search(r"\b(?:quarr(?:y|ies)|aggregate (?:site|licen[cs]e|pit|extraction|wash[- ]water))\b", title + " " + scope):
        return "Quarries and aggregates"
    if re.search(r"\b(?:exploration permits?|exploration plan|mechanized exploration|mineral exploration)\b", title + " " + scope):
        return "Mineral exploration"
    if re.search(r"\b(?:mines?|mining|mineral processing|ore processing|tailings|haul[- ]trucks?)\b", title + " " + scope):
        return "Mine development, operations and equipment"
    return None


def sector_matches(row, key, terms):
    return mining_category(row) is not None if key == "mining" else matches(row, terms)


def mining_research(current, historical):
    content = ('<h2>Ontario mining and quarry project intelligence</h2>'
               '<p>Follow mine construction, exploration, existing mine operations and aggregate sites separately. '
               'A permit renewal is not a purchase order; exploration approval is not a mine construction award. '
               'Read each source-linked profile for documented scope and procurement status.</p>')
    for heading, entries, limit in (
        ("Current matching research", current, None),
        ("Dated project research from the archive", historical, 8),
    ):
        content += "<h2>" + esc(heading) + "</h2>"
        if not entries:
            content += "<p>No matching record in this selection.</p>"
            continue
        for category in ("Mine development, operations and equipment", "Mineral exploration", "Quarries and aggregates"):
            selected = [row for row in entries if mining_category(row) == category]
            if selected:
                content += "<h3>" + esc(category) + "</h3>" + directory_cards(selected[:limit], trade=True)
    content += ('<h2>Supplier research areas</h2><p>Crushing and grinding, mineral separation, slurry pumps, '
                'dewatering, filtration, material handling, dust control, power systems and site services '
                'are categories to investigate. Their inclusion does not imply a specific project has an open package.</p>')
    return content


def specialist_supplier_context(key):
    """Editorial qualification guidance, with links to existing sector hubs."""
    details = {
        "roads-bridges": (
            "Road rehabilitation contractors in Ontario: qualifying opportunities",
            "For road rehabilitation and bridge work, confirm whether the notice is a public tender, an invitation restricted to prequalified contractors, an awarded project or a construction progress update. Review roadway limits, pavement and drainage scope, traffic management, bonding and eligibility in the issuer documents. Potential subcontracting must be verified with the prime contractor; a project update is not an invitation to bid.",
            ("watermain-construction", "stormwater-drainage", "construction")),
        "pumping-stations": (
            "Pump, motor, drive and controls packages",
            "For a Canadian pumping station upgrade, check the equipment schedules and contract divisions to determine who supplies the drive package: the owner, prime contractor, pump vendor or electrical integrator. Confirm design duty, motor power, controls, redundancy, bypass and commissioning requirements. A permit does not establish a new equipment order.",
            ("water-treatment", "watermain-construction", "equipment")),
        "water-treatment": (
            "Municipal water and wastewater equipment purchasing",
            "Distinguish plant expansion, septage receiving, sludge handling, treatment and equipment maintenance. For cooperative purchasing, check participating organizations, eligibility, contract scope and the actual procurement documents. Track pumps, screening, filtration, dosing and controls only where supported by specifications.",
            ("pumping-stations", "watermain-construction", "equipment")),
        "equipment": (
            "Industrial equipment procurement and supplier qualification",
            "Compare plant investments, equipment specifications, tender notices and contract awards. Identify which organization controls the purchase, whether equipment is already installed, and what specifications, delivery and commissioning requirements apply. Capital investment is not available supplier spending.",
            ("manufacturing", "factory-automation", "pumping-stations", "mining")),
        "watermain-construction": (
            "Watermain design, installation and rehabilitation",
            "Identify the project limits, pipe material, diameter, pressure testing, connections and construction method from the original engineering and tender documents. Distinguish design consultant selection from a construction contract; verify eligibility, bid dates and actual material requirements.",
            ("pumping-stations", "water-treatment", "roads-bridges")),
    }
    if key not in details:
        return ""
    heading, copy, related = details[key]
    return ('<section class="seo-card"><h2>' + esc(heading) + '</h2><p>' + esc(copy)
            + '</p><p>Related industry research: '
            + ' · '.join(link("industries/" + item + ".html", SECTORS[item][0]) for item in related)
            + '</p></section>')


def market_research(current, historical, trade=False):
    content = "<h2>Current matching research</h2>"
    content += directory_cards(current, trade) if current else "<p>No matching tender in the current public selection.</p>"
    if historical:
        content += (
            "<h2>Recent project research from the archive</h2>"
            "<p>Dated project milestones and past tenders. Check the linked brief for the recorded stage and original documents.</p>"
            + directory_cards(historical[:8], trade)
        )
    return content


# Explicit editorial histories for exact approved record IDs. Dates are source
# events, not inferred dates or automated private-register identity matches.
LIFECYCLE_HISTORY = {
    "lifecycle:LC-043": [
        ("2025-10", "Groundbreaking for the Cobourg addition", "https://todaysnorthumberland.ca/2026/09/15/video-photo-gallery-canadian-manufacturer-goes-on-the-offense-with-major-cobourg-expansion/amp/"),
        ("2026-09-15", "Expanded building opened, with a new chromium carbide overlay product line reported", "https://todaysnorthumberland.ca/2026/09/15/video-photo-gallery-canadian-manufacturer-goes-on-the-offense-with-major-cobourg-expansion/amp/"),
        ("2026-09-24", "Ontario announcement detailed the site investment and five equipment or integration categories", "https://davidpiccinimpp.ca/ontario-welcomes-over-5-4m-manufacturing-investment-in-cobourg/"),
    ],
    "lifecycle:LC-230": [("2026-11-12", "Cambridge facility expansion completed", "https://www.bwxt.com/bwxt-completes-cambridge-facility-expansion-prepares-for-future-nuclear-new-build/")],
    "lifecycle:LC-004": [("2026-11-10", "Ontario announced manufacturing investment", "https://news.ontario.ca/en/release/1008266/ontario_welcomes_more_than_44_million_advanced_manufacturing_investment_in_oakville")],
    "lifecycle:LC-231": [("2026-10-21", "Open house marked building completion and integrated line commissioning", "https://www.atlasengineeredproducts.com/news/atlas-engineered-products-reports-q3-2026-financial-and-operating-results"), ("2026-11-26", "Ontario announced conditional funding support", "https://news.ontario.ca/en/release/1008328/ontario-investing-more-than-36-million-to-grow-made-in-ontario-wood-manufacturing")],
    "lifecycle:LC-165": [("2026-11-10", "OPG disclosed Unit 1 schedule and cost reassessment", "https://www.opg.com/news-resources/newsroom/media-releases/release/opg-reports-2026-third-quarter-financial-results/")],
    "lifecycle:LC-164": [("2026-09-21", "Two major refurbishment contracts announced", "https://www.opg.com/news-resources/newsroom/our-stories/story/a-new-era-set-to-begin-at-opgs-pickering-nuclear-station/"), ("2026-09-30", "Last of four units removed from service", "https://www.opg.com/power-generation/our-power/nuclear/pickering-nuclear/")],
    "lifecycle:LC-144": [("2026-06-23", "Prime RFP closed", "https://www.infrastructureontario.ca/en/news-and-media/news/bowmanville-hospital-redevelopment/request-for-proposals-closed-lakeridge-health-bowmanville-hospital-redevelopment/")],
    "lifecycle:LC-101": [("2025-10-16", "RFQ issued", "https://www.infrastructureontario.ca/en/what-we-do/projectssearch/yonge-north-subway-extension-stations-rail-systems/"), ("2026-05-28", "RFP issued", "https://www.infrastructureontario.ca/en/what-we-do/projectssearch/yonge-north-subway-extension-stations-rail-systems/")],
    "lifecycle:LC-227": [
        ("2026-09-24", "EllisDon appointed general contractor", "https://www.st-thomas.org/megasite/powerco-advances-st-thomas-gigafactory-with-ellisdon-appointment-and-phased-development-approach"),
    ],
    "lifecycle:LC-007": [
        ("2026-11-24", "Major long-lead commitments exceeded CAD 500 million", "https://genmining.com/news/2026/generation-mining-secures-all-major-long-lead-equi-21206/"),
        ("2026-11-27", "Convertible note financing closed", "https://genmining.com/news/2026/generation-mining-completes-100-million-convertible-note-offering/"),
    ],
    "lifecycle:LC-189": [
        ("2026-07-29", "Advanced exploration surface construction approximately 93% complete; detailed engineering approximately 50%", "https://kinrossworld.kinross.com/English/news-and-investors/news-releases/press-release-details/2026/Kinross-reports-strong-2026-second-quarter-results/default.aspx"),
    ],
    "ontario-ero:026-0249": [
        ("2026-12-03", "Broader-site gas connection upgrade completed; facility equipment did not require changes", "https://www.stockwatch.com/News/Item/Z-C!YES-3890988/C/YES"),
        ("2026-12-04", "Air approval amendment published", "https://ero.ontario.ca/notice/026-0249"),
    ],
    "corporate:hitachi-guelph-fleet-manufacturing": [
        ("2026-12-03", "Fleet framework announced by Troilus, Hitachi and Wajax", "https://www.hitachicm.com/us/en/news/2026/troilus--hitachi-and-wajax-announce-mining-fleet-partnership-to-/"),
    ],
    "infrastructure-ontario:north-york-general-patient-care-tower-selection": [
        ("2025-01-06", "Qualifications requested", "https://www-prod.infrastructureontario.ca/en/what-we-do/projectssearch/north-york-general-hospital-patient-care-tower/"),
        ("2025-08-28", "Proposals invited", "https://www-prod.infrastructureontario.ca/en/what-we-do/projectssearch/north-york-general-hospital-patient-care-tower/"),
        ("2026-03-05", "Proposal submission closed", "https://www-prod.infrastructureontario.ca/en/what-we-do/projectssearch/north-york-general-hospital-patient-care-tower/"),
    ],
    "infrastructure-ontario:ontario-line-egs-target-price": [
        ("2024-02", "Trillium Guideway Partners selected for the development phase", "https://www.infrastructureontario.ca/en/news-and-media/news/subway-ontario-line-elevated-guideway-and-stations/agreement-signed-for-ontario-line-elevated-guideway-and-stations/"),
    ],
}

# Explicitly reviewed business contact routes that can remain on lifecycle pages.
LIFECYCLE_ARCHIVE_CONTACT_IDS = {"lifecycle:LC-043"}

def evidence(url, label):
    if not url or not url.startswith("https://"):
        return ""
    return '<a href="' + esc(url) + '" rel="noopener noreferrer">' + esc(label) + '</a>'

def lifecycle_items(rows):
    """Named approved non-tender briefs, newest evidence first."""
    return sorted((r for r in rows if r.get("company") and
                   r["company"].casefold() not in {"unknown", "not confirmed", "tenant/operator not confirmed"}
                   and not r.get("bid_deadline") and
                   not r.get("stage","").lower().startswith(("open ", "restricted "))),
                  key=lambda r: (r["source_date"], r["id"]), reverse=True)


def lifecycle_industry(r):
    # Broad browsing categories, not a verified industry classification.
    hay = " ".join(str(r.get(k,"")) for k in ("company","title","scope")).casefold()
    for category, words in (
        ("Healthcare", ("hospital","patient care","seniors care","medical research","long-term care")),
        ("Mining & aggregates", ("mine ","mining","quarry","aggregate","exploration permit","gold corp","tailings")),
        ("Energy & utilities", ("renewable gas","biochar","power generation","electricity transmission","hydro one","substation")),
        ("Infrastructure", ("watermain","wastewater","water treatment","sewage","guideway","freeway","road reconstruction","pumping station")),
        ("Manufacturing", ("manufacturing","machining","fabrication","food processing","dairy plant","industrial production","factory","production machinery")),
    ):
        if any(word in hay for word in words):
            return category
    return "Other industrial" if r.get("lane") == "industrial_equipment" else "Commercial & institutional"


def lifecycle_stage(r):
    s = r.get("stage","").casefold()
    if any(x in s for x in ("commission","operational","operations started","opened")):
        return "Commissioning / operations"
    if any(x in s for x in ("under construction","construction delayed","topped off","construction underway")):
        return "Construction"
    if any(x in s for x in ("contract awarded","prime contract","awarded")) and "not verified" not in s:
        return "Awarded"
    if any(x in s for x in ("design","proponent selected")):
        return "Design"
    if any(x in s for x in ("funding","investment","funded")):
        return "Investment / funding"
    if any(x in s for x in ("issued","granted","approved","approval amendment granted")):
        return "Approvals / permits"
    if any(x in s for x in ("proposed","requested","planning","application","announced","expected")):
        return "Planning / proposed"
    return "Other / unclassified"


# Keyword-based research navigation, not verified package availability.
SUPPLIER_TERMS = {
    "Pumps & fluid systems": r"\b(pumps?|pumping|valves?|hydraulics?|dewatering|fluid handling)\b",
    "Electrical & power systems": r"\b(electrical|switchgear|transformers?|substations?|generators?|power distribution|transmission lines?)\b",
    "Automation & robotics": r"\b(automation|robotics?|robotic|plc|scada|process controls?|instrumentation)\b",
    "Machining & fabrication": r"\b(cnc|machining|fabrication|welding|machine tools?|metrology)\b",
    "HVAC & mechanical": r"\b(hvac|mechanical|boilers?|chillers?|ventilation|refrigeration|cooling towers?)\b",
    "Water & environmental systems": r"\b(wastewater|sewage|filtration|water treatment|stormwater|environmental remediation)\b",
    "Civil & concrete works": r"\b(civil|concrete|excavation|earthworks?|paving|road rehabilitation|bridges?)\b",
    "Building & roofing trades": r"\b(roofing|roofs?|cladding|building envelope|fit.out|drywall|structural steel)\b",
    "Fire & security systems": r"\b(fire protection|fire alarms?|sprinklers?|access control|security systems?)\b",
    "Mining & drilling services": r"\b(drilling|geophysics|geochemical|mineral processing|crushers?|mine development)\b",
    "Material handling & storage": r"\b(conveyors?|material handling|warehousing|storage racks?|cranes?|lifting equipment)\b",
    "Food processing & packaging": r"\b(food processing|food preservation|packaging|dairy processing|pasteuri[sz]ation)\b",
    "Engineering & design": r"\b(engineering|feasibility|design services?|design consulting|geotechnical)\b",
    "Maintenance & inspection": r"\b(maintenance|refurbishment|overhauls?|inspection|non.destructive testing|ndt)\b",
}


def supplier_tags(text):
    return [label for label, pattern in SUPPLIER_TERMS.items()
            if re.search(pattern, text or "", re.I)]


def supplier_status(row):
    stage = lifecycle_stage(row)
    if stage == "Awarded":
        return "Award mentioned — verify scope"
    if stage in {"Planning / proposed", "Approvals / permits", "Design", "Investment / funding"}:
        return "Early-stage research"
    return "Monitor / verify purchasing"


# Research classifications are secondary signals, not open procurement claims.
COMMERCIAL_TOPICS = (
    "Supplier qualification route", "Subcontracting research", "Maintenance prospect",
    "Closed / awarded package research",
)
CONTACT_ROLES = (
    "Procurement channel", "Supplier registration portal", "Contractor inquiry",
    "General corporate / proponent inquiry", "Planning / regulatory information",
    "Program / funding information", "Unclassified public inquiry",
)


def contact_roles(row, release_ids):
    # Never derive a public contact from unreleased evidence or from project scope.
    if row.get("id") not in release_ids or not row.get("contact_source_url") or not row.get("public_contact"):
        return []
    contact = str(row["public_contact"]).casefold()
    roles = []
    # Classify positive role descriptions; exclude disclaimers about missing authority.
    if re.search(r"\b(?:supplier registration|vendor registration|supplier portal|vendor portal)\b", contact):
        roles.append("Supplier registration portal")
    if re.search(r"\b(?:township procurement|municipal procurement|county procurement|board procurement|contract specialist|contracting authority through|procurement via|procurement through|procurement portal|procurement department|purchasing department)\b", contact):
        roles.append("Procurement channel")
    if re.search(r"\b(?:prime contractor|general contractor|construction manager)\s+(?:contact|enquir|inquir|office|portal)", contact):
        roles.append("Contractor inquiry")
    if re.search(r"\b(?:corporate (?:enquir|inquir|contact|channel)|proponent (?:business address|office|corporate contact)|business development (?:officer|partnership)|vp business development|president and ceo)\b", contact):
        roles.append("General corporate / proponent inquiry")
    if re.search(r"\b(?:planning agent|planning officer|planning department|ministry consultation contact|permit enquiries|approval enquiries|regulator)\b", contact):
        roles.append("Planning / regulatory information")
    if re.search(r"\b(?:program information|program enquiry|program inquiry|funding information|application and information.session|agricultural information contact centre)\b", contact):
        roles.append("Program / funding information")
    return roles or ["Unclassified public inquiry"]


def commercial_topics(row, release_ids):
    result = [supplier_status(row)]
    roles = contact_roles(row, release_ids)
    stage = str(row.get("stage") or "").casefold()
    if "Supplier registration portal" in roles:
        result.append("Supplier qualification route")
    # Only affirmative stage wording, not speculative future packages in follow-up text.
    if re.search(r"\b(?:prime contractor (?:appointed|selected|awarded|identified)|prime contract awarded|general contractor (?:appointed|selected|awarded))\b", stage) and not re.search(r"\b(?:unverified|not (?:confirmed|verified|appointed|selected)|pending)\b", stage):
        result.append("Subcontracting research")
    if re.search(r"\b(?:maintenance|overhaul|refurbishment|rehabilitation|inspection)\b", stage) and not re.search(r"\b(?:completed|cancelled|not (?:confirmed|verified)|unverified)\b", stage):
        result.append("Maintenance prospect")
    if supplier_status(row) == "Award mentioned — verify scope" or re.search(r"\b(?:already contracted|contract already awarded|tender closed|award confirmed|contractor already appointed)\b", stage):
        result.append("Closed / awarded package research")
    return result


def supplier_tag_markup(tags):
    return ('<p class="lc-supplier-label">Topics mentioned in research:</p>'
            '<div class="lc-supplier-tags">' + "".join('<span>' + esc(tag) + '</span>' for tag in tags) + '</div>') if tags else ""


def lifecycle_contact(r, release_ids):
    contact = r.get("public_contact") if r["id"] in release_ids and r.get("contact_source_url") else None
    return (esc(contact) + " · " + evidence(r["contact_source_url"], "Contact source")
            if contact else "Named contact or current business route not verified.")


def lifecycle_timeline(r):
    events = [(r["source_date"], r.get("stage") or "Source milestone", r["source_url"])]
    events += [event for event in LIFECYCLE_HISTORY.get(r["id"], []) if event[0] < r["source_date"]]
    timeline = "".join('<li><time>' + esc(d) + '</time><span>' + esc(event) + ' · ' + evidence(url,"Source") + '</span></li>'
                       for d,event,url in sorted(events, reverse=True))
    return ('<ol class="lc-timeline">' + timeline + '</ol>' +
            ('<p class="lc-note">Only one dated milestone established so far; earlier history still requires research.</p>' if len(events)==1 else ''))


def lifecycle_value(r):
    for key,basis in (("project_value_cad","project_value_basis"),("construction_cost_estimate_cad","construction_cost_basis")):
        v = r.get(key)
        if isinstance(v,(int,float)) and not isinstance(v,bool) and v >= 0 and r.get(basis):
            return v, r[basis]
    return None, ""


# A conservative municipality allowlist for the Province's 21-area GGH geography.
# Ambiguous, province-wide and unmapped dossier locations remain unclassified.
# https://www.ontario.ca/document/size-and-location-urban-growth-centres-greater-golden-horseshoe/introduction
GGH_LOCATIONS = frozenset(x.casefold() for x in (
    "Ajax", "Alliston", "Aurora", "Barrie", "Bolton", "Bowmanville", "Brampton",
    "Brantford", "Burlington", "Burlington to St. Catharines", "Caledon", "Cambridge",
    "Centre Wellington", "Clarington", "Collingwood", "Durham Region", "Elora",
    "Fergus", "Guelph", "Guelph-Eramosa", "Halton Hills", "Halton Region", "Hamilton",
    "Kawartha Lakes", "King Township", "Kitchener", "Kitchener–Guelph", "Lindsay",
    "Markham", "Midland", "Milton", "Mississauga", "Mississauga and Brampton",
    "New Tecumseth / Adjala-Tosorontio", "Newmarket", "Niagara Falls", "Niagara Region",
    "Niagara-on-the-Lake", "Oakville", "Orillia", "Oro-Medonte", "Oshawa", "Peel / Dufferin",
    "Peel Region", "Peterborough", "Pickering", "Port Colborne", "Puslinch",
    "Puslinch / Wellington County", "Ramara", "Richmond Hill", "Shelburne", "Simcoe County",
    "St. Catharines", "Thorold", "Toronto", "Toronto / York Region", "Uxbridge",
    "Vaughan", "Waterloo", "Waterloo Region", "Wellington", "Whitby", "York Region",
    "Brock", "Scugog", "East Gwillimbury", "Georgina", "Whitchurch-Stouffville",
    "Whitchurch Stouffville", "King", "Orangeville", "Dufferin County", "Wellington County",
    "Brant", "Brant County", "Haldimand County", "Haldimand", "Grimsby", "Lincoln",
    "Fort Erie", "Welland", "Pelham", "Wainfleet", "West Lincoln", "Cobourg", "Port Hope",
    "Northumberland County", "Peterborough County", "Innisfil", "Bradford West Gwillimbury",
    "New Tecumseth", "Adjala-Tosorontio", "Clearview", "Essa", "Springwater", "Tiny",
    "Tay", "Penetanguishene", "Severn", "Wasaga Beach", "Woolwich", "Wilmot",
    "Wellesley", "North Dumfries", "Mapleton", "Minto", "Erin", "Wellington North",
))


def research_market(location):
    return "ggh" if str(location or "").strip().casefold() in GGH_LOCATIONS else ""


def lifecycle_rank_value(r):
    """Only rank positive, explicitly project-scale amounts; retain all raw evidence."""
    value, basis = lifecycle_value(r)
    if value is None:
        return None
    text = str(basis).casefold()
    # Contributions, funding and package/contract/financing values are not total costs.
    # A statement that the total includes a contribution is not itself a contribution.
    if re.search(r"\bnot (?:the )?(?:total|entire|project capital|[a-z0-9/]+ construction cost)\b", text):
        return None
    if re.search(r"\b(?:financing package|financing across|repayable contribution|federal contribution announced|combined federal/provincial funding|prime target price|prime contract awarded|value of two announced major awarded contracts)\b", text):
        return None
    if re.search(r"\b(?:total project cost|total project value|total hub project cost|construction (?:budget|cost|estimate)|project (?:investment|budget|cost estimate|capital cost)|(?:announced|reported|potential|expansion|completed|enhancement|originally announced|rounded owner-reported|lower bound of) (?:[a-z'-]+ )?investment|investment disclosed|investment cited|retooling plan|exploration budget|approved capital budget|capital cost estimate)\b", text):
        return value
    return None


def lifecycle_financial_display(r):
    """Show approved financial evidence without conflating funding with project cost."""
    value, basis = lifecycle_value(r)
    disclosure = str(r.get("procurement_value_status") or "").strip()
    # Use the approved full disclosure verbatim, including its caveats.
    # Never extract an amount from unstructured scope into a numeric ranking.
    monetary_disclosure = disclosure if re.search(r"(?:\bCAD\s*\$?\s*\d|\$\s*\d)", disclosure, re.I) else ""
    if value is not None and lifecycle_rank_value(r) is None:
        return (f'<p class="lc-financial-basis"><strong>Reported financial information:</strong> CAD {value:,.0f} — {esc(basis)}</p>'
                + ('<p class="lc-financial-basis">' + esc(monetary_disclosure) + '</p>' if monetary_disclosure else "")
                + '<p class="lc-note">Not used in project-value ranking.</p>')
    if value is not None:
        return f'<p class="lc-value" title="{esc(basis)}">CAD {value:,.0f}</p><p class="lc-financial-basis">{esc(basis)}</p>' + (
            '<p class="lc-financial-basis"><strong>Funding / procurement context:</strong> ' + esc(monetary_disclosure) + '</p>' if monetary_disclosure else "")
    if monetary_disclosure:
        return '<p class="lc-financial-basis"><strong>Reported financial information:</strong> ' + esc(monetary_disclosure) + '</p><p class="lc-note">Total project cost not verified.</p>'
    return '<p class="lc-note">Project cost not verified.</p>'


def contextual_project_links(row):
    """Link approved project briefs to relevant existing research hubs."""
    related = []
    city = str(row.get("city") or "").strip().casefold()
    for key, (name, _) in CITIES.items():
        if city == name.casefold():
            related.append(link("cities/" + key + ".html", name + " commercial and industrial projects"))
            break
    for key, (title, audience, guide, terms) in SECTORS.items():
        if sector_matches(row, key, terms):
            related.append(link("industries/" + key + ".html", title))
    if not related:
        return ""
    return '<section class="seo-card"><h2>Related Ontario project research</h2><p>Explore related research by location or documented scope. Category matches do not establish open procurement.</p><ul>' + "".join("<li>" + item + "</li>" for item in related) + "</ul></section>"


def supplier_summary(r, contact_ids):
    stage = r.get("stage") or "Stage unconfirmed"
    closing = r.get("bid_deadline")
    follow = r.get("supplier_follow_up") if r["id"] in contact_ids else None
    if not follow:
        follow = ("Check the issuer’s addenda and award notice for the outcome." if closing else
                  "Check the owner’s next procurement notice or contract award for package timing and contractor selection.")
    return (
        '<section class="seo-card"><h2>Supplier briefing</h2><dl class="seo-facts">'
        '<dt>Project scope</dt><dd>' + esc(r["scope"]) + '</dd>'
        '<dt>Latest documented stage</dt><dd>' + esc(r["source_date"]) + ' · ' + esc(stage) + '</dd>'
        '<dt>Award and package status</dt><dd>' + esc(r.get("procurement_value_status")
            or "A separate package award has not been established in this brief.") + '</dd>'
        + ('<dt>Published bid deadline</dt><dd>' + esc(closing) + '</dd>' if closing else '')
        + '<dt>Supplier follow-up</dt><dd>' + esc(follow) + '</dd>'
        '<dt>Inquiry route</dt><dd>' + lifecycle_contact(r, contact_ids) + ' · '
        + evidence(r["source_url"], "Original project notice") + '</dd></dl></section>'
    )


def lifecycle_profile(r, release_ids, publication_event=None, photo=""):
    contact = lifecycle_contact(r, release_ids)
    roles = contact_roles(r, release_ids)
    topics = commercial_topics(r, release_ids)
    follow = r.get("supplier_follow_up") or "Verify the next project milestone and procurement route."
    tags = supplier_tags(" ".join(str(r.get(k) or "") for k in
                                 ("title", "scope", "equipment_quantity_summary", "supplier_follow_up")))
    change = ""
    if publication_event:
        stamp = publication_event["published_at"]
        date = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(ZoneInfo("America/Toronto")).date().isoformat()
        change = (f'<section class="seo-card lc-change" id="project-update"><h2>What changed</h2>'
                  f'<p>{esc(publication_event["summary"])}</p>'
                  f'<p>Published <time datetime="{esc(stamp)}">{esc(date)}</time></p></section>')
    return (f'<p class="seo-eyebrow">LATEST RECORDED MILESTONE · {esc(r["source_date"])}</p>'
            f'<h1>{esc(r["title"])}</h1><p class="seo-lead">{esc(r["company"])} · {esc(r["city"])}</p>'
            '<section class="seo-card lc-commercial-brief" aria-label="Commercial summary">'
            '<h2>Commercial intelligence at a glance</h2><div class="lc-profile-facts">'
            f'<div><span>Project stage</span><strong>{esc(r.get("stage") or "Stage unconfirmed")}</strong></div>'
            f'<div><span>Commercial status</span><strong>{esc(supplier_status(r))}</strong></div>'
            '<div><span>Financial context</span>' + lifecycle_financial_display(r) + '</div></div>'
            '<p class="lc-note">Research lead, not a verified open order. Check the original evidence before approaching the organization.</p>'
            + supplier_tag_markup(tags)
            + (f'<p><strong>Research directions:</strong> {esc("; ".join(topics[1:]))}</p>' if len(topics) > 1 else "")
            + '<h3>Recommended supplier follow-up</h3><p>' + esc(follow) + '</p>'
            '<p><strong>Contact role:</strong> ' + esc("; ".join(roles) if roles else "Not verified") + '</p>'
            '<p><strong>Public inquiry route:</strong> ' + contact + '</p>'
            '<div class="lc-profile-actions">' + evidence(r["source_url"], "Open original project source") +
            '<a href="/request-sample.html">Request tailored intelligence</a>'
            '<a href="/project-lifecycles.html">Back to project directory</a></div></section>'
            + change + photo +
            '<div class="lc-profile-grid">'
            f'<section class="seo-card"><h2>Project overview &amp; investment</h2><dl class="lc-facts">'
            f'<dt>Location</dt><dd>{esc(r.get("address") or "Exact site not established")}</dd>'
            f'<dt>Recorded stage</dt><dd>{esc(r.get("stage"))}</dd><dt>Latest development</dt><dd>{esc(r["scope"])}</dd></dl>'
            + lifecycle_financial_display(r) + '</section>'
            '<section class="seo-card"><h2>Dated lifecycle timeline</h2>' + lifecycle_timeline(r) + '</section>'
            f'<section class="seo-card"><h2>Equipment &amp; awarded packages</h2><p>{esc(r.get("equipment_quantity_summary") or "See documented scope; a separate equipment schedule is not established.")}</p>'
            f'<p>{esc(r.get("procurement_value_status") or "No separately verified package award data.")}</p></section>'
            f'<section class="seo-card"><h2>Owners, consultants, contractors &amp; suppliers</h2><p>{esc(r["company"])}</p>'
            '<p class="lc-note">Organizations named in the approved brief. Individual roles, suppliers and awards are not assumed; consult the documented scope above.</p></section>'
            f'<section class="seo-card"><h2>Outstanding &amp; potential requirements</h2><p>{esc(follow)}</p>'
            '<p class="lc-note">Research direction, not proof of an open order or unawarded package.</p></section>'
            f'<section class="seo-card"><h2>Contact directory</h2><p>{contact}</p><p class="lc-note">Verify the current role; purchasing authority is not confirmed.</p></section>'
            '<section class="seo-card"><h2>Original source documents</h2><p>' + evidence(r["source_url"],"Original project source") +
            (' · ' + evidence(r["contact_source_url"],"Public contact source") if r["id"] in release_ids and r.get("contact_source_url") else '') +
            '</p><p>Individual timeline sources are linked above.</p></section></div>')



def load_tracking_index(path):
    """Explicit operator-approved identity-only search index; no raw research data."""
    if not path.is_file():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != 1 or not isinstance(payload.get("entries"), list):
        raise ValueError("Invalid tracking index")
    seen = set()
    for row in payload["entries"]:
        if (set(row) != {"id","name","location"} or
            not all(isinstance(row[k], str) and row[k].strip() for k in row) or
            not re.fullmatch(r"LC-[0-9]{3,6}",row["id"]) or row["id"] in seen):
            raise ValueError("Invalid or duplicate tracking identity")
        seen.add(row["id"])
    return payload["entries"]


def reconcile_directory(original_tracking, public_rows, master_path):
    """Use the master crosswalk for identity/search only, never as publication evidence."""
    if not master_path.is_file():
        return list(original_tracking), {}, None
    master = json.loads(master_path.read_text(encoding="utf-8"))
    if master.get("schema") != 1 or not isinstance(master.get("projects"), list):
        raise ValueError("Invalid consolidated lifecycle register")
    original = {r["id"]: r for r in original_tracking}
    eligible = {r["id"] for r in lifecycle_items(public_rows)}
    public_ids = {}
    seen = set()
    resolved = set()
    new_visible = set()
    for p in master["projects"]:
        pid = p["id"]
        if not isinstance(pid, str) or not re.fullmatch(r"LC-[0-9]{3,6}", pid) or pid in seen:
            raise ValueError("Invalid or duplicate consolidated identity")
        seen.add(pid)
        if p.get("origin") == "original_register" and pid not in original:
            raise ValueError("Unknown original identity")
        if p.get("origin") not in {"original_register", "approved_public_research"}:
            raise ValueError("Unknown identity origin")
        for rid in p["public_record_ids"]:
            if rid not in eligible:
                continue
            if rid in public_ids:
                raise ValueError("Conflicting public record identity")
            public_ids[rid] = pid
            if pid in original:
                resolved.add(pid)
            elif p["origin"] == "approved_public_research":
                new_visible.add(pid)
    if not set(original).issubset(seen):
        raise ValueError("Original tracking identities missing")
    pending = [r for r in original_tracking if r["id"] not in resolved]
    stats = (len(original) + len(new_visible), len(resolved) + len(new_visible))
    return pending, public_ids, stats


def lifecycle_publication_events(path, items, public_ids):
    """Explicit editorial publication events only; never infer freshness from review or source date."""
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != 1 or not isinstance(payload.get("events"), list):
        raise ValueError("Invalid lifecycle publication event ledger")
    eligible = {r["id"]: r for r in items}
    latest = {}
    for event in payload["events"]:
        rid, pid = event["record_id"], event["project_id"]
        stamp = dt.datetime.fromisoformat(event["published_at"].replace("Z", "+00:00"))
        if stamp.tzinfo is None or event["kind"] not in {"new", "updated"} or not event["summary"].strip():
            raise ValueError("Invalid lifecycle publication event")
        if rid not in eligible or public_ids.get(rid) != pid:
            continue  # Never promote unapproved or unmapped records.
        previous = latest.get(pid)
        if previous is None or stamp > dt.datetime.fromisoformat(previous["published_at"].replace("Z", "+00:00")):
            latest[pid] = event
    return {event["record_id"]: dict(event, company=eligible[event["record_id"]]["company"],
            href=BASE + project_path(eligible[event["record_id"]])) for event in latest.values()}


def lifecycle_dossiers(rows, release_ids, today=None, tracking=(), public_ids=None, master_stats=None, publication_events=None, dossiers=(), photo_root=None):
    items = lifecycle_items(rows)
    linked_dossiers = {r["record_id"]: r for r in dossiers if r.get("record_id")}
    standalone_dossiers = [r for r in dossiers if not r.get("record_id")]
    # Count distinct published documents, not just directory cards. Linked dossiers
    # have their own published pages but share a card with their lifecycle brief.
    published_document_count = len(items) + len(dossiers)
    public_ids = public_ids or {}
    publication_events = publication_events or {}
    if not items and not tracking and not dossiers:
        return "<p>No project records available yet.</p>"
    today = today or dt.datetime.now(ZoneInfo("America/Toronto")).date()
    recent = sum(0 <= (today - dt.date.fromisoformat(r["source_date"])).days <= 6 for r in items)
    def options(values, label):
        return '<option value="">' + esc(label) + '</option>' + "".join(
            f'<option value="{esc(v)}">{esc(v)}</option>' for v in sorted(set(values)))
    master_summary = ""
    if master_stats is not None:
        total, linked = master_stats
        master_summary = (f'<p class="lc-note"><strong>{total} registered project identities</strong> · '
                          f'{linked} linked to published lifecycle briefs. '
                          'Published briefs can include several milestones for a project; '
                          'the remaining identity-only entries are shown separately.</p>')
    controls = f'''<section class="lc-dashboard" aria-label="Project directory"><details class="lc-coverage"><summary>Research coverage and methodology</summary>{master_summary}
      <div class="lc-stats"><div><strong>{published_document_count}</strong><span>Published project research records</span></div><div><strong>{len(tracking)}</strong><span>Tracking-only entries</span></div><div><strong>{len(dossiers)}</strong><span>Detailed investigations available</span></div><div><strong>{recent}</strong><span>Published briefs with milestones in the last 7 days</span></div></div><p class="lc-note">Search every published brief and detailed dossier in one directory. The published total counts each brief and each separately published investigation as a research document. Linked investigations share a directory card with their project brief. The total is not a count of unique projects; tracking-only entries are excluded.</p><p id="lc-result-breakdown" class="lc-note">{published_document_count} published research records · {len(dossiers)} with detailed research · {len(items) + len(standalone_dossiers)} published directory entries · {len(tracking)} tracking-only entries</p></details>
      <div class="lc-controls"><label>Search<input id="lc-search" type="search" placeholder="Company, project, equipment…"></label>
      <label>Industry<select id="lc-industry">{options([lifecycle_industry(r) for r in items] + [r["sector"] for r in dossiers] + (["Unclassified"] if tracking else []),"All industries")}</select></label>
      <label>Location<select id="lc-location">{options([r["city"] for r in items] + [r["location"] for r in tracking] + (["Ontario"] if dossiers else []),"All Ontario")}</select></label>
      <label>Stage<select id="lc-stage">{options([lifecycle_stage(r) for r in items] + (["Detailed research"] if dossiers else []) + (["Tracking / verification pending"] if tracking else []),"All stages")}</select></label>
      </div><details class="lc-advanced" id="lc-advanced"><summary>Advanced filters</summary><div class="lc-controls">
      <label>Products &amp; services<select id="lc-supplier">{options(SUPPLIER_TERMS,"All supplier topics")}</select></label>
      <label>Commercial status<select id="lc-commercial">{options(["Early-stage research","Award mentioned — verify scope","Monitor / verify purchasing","Detailed research — verify purchasing","Tracking only"] + list(COMMERCIAL_TOPICS),"All commercial statuses")}</select></label>
      <label>Publication recency<select id="lc-recency"><option value="">Any publication date</option><option value="7">Published in last 7 days</option><option value="30">Published in last 30 days</option></select></label>
      <label>Contact availability<select id="lc-contact"><option value="">Any contact status</option><option value="route">Public inquiry route on file</option></select></label>
      <label>Contact role<select id="lc-contact-role">{options(CONTACT_ROLES,"All contact roles")}</select></label>
      <label>Regional market<select id="lc-region"><option value="">All Ontario</option><option value="ggh">Greater Golden Horseshoe</option></select></label>
      <label>Reported project-scale amount<select id="lc-investment"><option value="">Any disclosed or unknown amount</option><option value="under1">Under CAD 1 million</option><option value="1to10">CAD 1–under 10 million</option><option value="10to100">CAD 10–under 100 million</option><option value="100to1000">CAD 100–under 1 billion</option><option value="over1000">CAD 1 billion and above</option><option value="unranked">No rankable project-scale amount</option></select></label>
      <label>Research depth<select id="lc-depth"><option value="">All research levels</option><option value="detailed">Detailed investigation</option><option value="brief">Published brief only</option><option value="tracking">Tracking only</option></select></label></div>
      <p class="lc-note">Regional matching uses identified municipalities in the provincial <a href="https://www.ontario.ca/document/size-and-location-urban-growth-centres-greater-golden-horseshoe/introduction">GGH geography</a>; ambiguous locations are excluded from the regional filter. Amount ranges exclude funding, financing and contract-only disclosures from ranking where their basis identifies them; figures may be conditional estimates, not available supplier spend.</p>
      <p class="lc-note">Supplier topics match terms mentioned in published research, including historical or awarded work. They are not confirmed requirements. Recency uses recorded publication events, not source dates. Commercial topics indicate research directions, not unawarded packages. Contact roles are based on published descriptions; none guarantees buyer authority. For open and restricted tenders, use the <a href="/opportunities.html">procurement board</a>.</p></details>
      <div class="lc-toolbar"><p id="lc-count" aria-live="polite">{len(items) + len(standalone_dossiers) + len(tracking)} research entries</p>
      <label>Sort <select id="lc-sort"><option value="recent">Latest updates first</option><option value="value">Highest reported value</option><option value="name">Company A–Z</option></select></label>
      <div class="lc-view" role="group" aria-label="Display view"><button type="button" data-view="grid" aria-pressed="true">Grid</button><button type="button" data-view="list" aria-pressed="false">List</button><button type="button" data-view="map" aria-pressed="false">Map</button></div>
      <button type="button" id="lc-reset">Clear filters</button></div>
      <div class="lc-watchlist" id="lc-watchlist" hidden><div><strong>My research watchlist</strong><p>Save project profiles and a preferred search on this browser. No account or email needed; no automatic notifications.</p></div>
      <label><input type="checkbox" id="lc-saved-only"> Show saved profiles only</label>
      <button type="button" id="lc-save-search">Save current filters</button><button type="button" id="lc-restore-search">Restore saved filters</button><button type="button" id="lc-clear-saved">Clear saved research</button>
      <p id="lc-watch-status" role="status" aria-live="polite"></p></div>
      <div id="lc-map-wrap" hidden><div id="lc-map" aria-label="Map of project briefs" role="region"></div><p id="lc-map-note" role="status"></p></div>
      <p id="lc-empty" hidden>No projects match these filters.</p>
      <p id="lc-display-count" class="lc-note" role="status" hidden></p>
      <noscript><p>All projects are listed below. Enable JavaScript to use filters and the map.</p></noscript>'''
    def card(r):
        v,basis = lifecycle_value(r)
        rank_value = lifecycle_rank_value(r)
        financial = lifecycle_financial_display(r)
        # Preserve unknown-cost caveats in expandable details, not the card headline.
        financial_note = ''.join(re.findall(r'<p class="lc-note">.*?</p>', financial))
        financial = re.sub(r'<p class="lc-note">.*?</p>', "", financial)
        photo = photo_markup(r["id"], photo_root, r)
        commercial = supplier_status(r)
        topics = commercial_topics(r, release_ids)
        roles = contact_roles(r, release_ids)
        tags = supplier_tags(" ".join(str(r.get(k) or "") for k in ("title","scope","equipment_quantity_summary","supplier_follow_up")))
        contact = lifecycle_contact(r, release_ids)
        has_contact = bool(r["id"] in release_ids and r.get("contact_source_url") and r.get("public_contact"))
        lat,lon = r.get("map_latitude"),r.get("map_longitude")
        precision = r.get("map_precision")
        coord = ""
        if isinstance(lat,(int,float)) and isinstance(lon,(int,float)) and 41 <= lat <= 57 and -96 <= lon <= -74 and precision in {"address","site_vicinity","municipality"}:
            coord = f' data-lat="{lat}" data-lon="{lon}" data-precision="{esc(precision)}"'
        href = BASE + project_path(r)
        export_context = " — ".join(str(x) for x in ([f"CAD {v:,.0f}", basis] if v is not None else []) if x)
        export_context = " | ".join(x for x in (export_context, r.get("procurement_value_status") or "") if x)
        export_attrs = f' data-financial-context="{esc(export_context)}" data-source-url="{esc(r["source_url"])}"'
        pid = public_ids.get(r["id"], "")
        event = publication_events.get(r["id"])
        freshness = (f' data-publication-kind="{esc(event["kind"])}" data-publication-at="{esc(event["published_at"])}"' if event else "")
        publication_date = dt.datetime.fromisoformat(event["published_at"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Toronto")).date().isoformat() if event else ""
        change = (f'<p class="lc-change"><strong>What changed:</strong> {esc(event["summary"])} · Published <time datetime="{esc(event["published_at"])}">{esc(publication_date)}</time></p>' if event else "")
        dossier = linked_dossiers.get(r["id"])
        detailed_attr = (f' data-detailed="true" data-research-record-count="2" data-dossier-id="{esc(dossier["id"])}" data-dossier-industry="{esc(dossier["sector"])}"' if dossier else "")
        detail_link = (f'<p class="lc-change"><strong>Detailed investigation {esc(dossier["id"])}:</strong> {esc(dossier["summary"])} <a href="/{esc(dossier["path"])}">Read detailed research</a></p>' if dossier else "")
        search = compact_search_text(" ".join([pid] + [str(r.get(k,"")) for k in ("company","title","city","scope","equipment_quantity_summary","supplier_follow_up","address")] + ([dossier["id"], dossier["markdown"]] if dossier else [])))
        return (f'<article class="lc-card" data-kind="published"{detailed_attr} data-project-id="{esc(pid)}" data-industry="{esc(lifecycle_industry(r))}" data-location="{esc(r["city"])}" data-stage="{esc(lifecycle_stage(r))}"'
                f' data-date="{esc(r["source_date"])}" data-name="{esc(r["company"])}" data-value="{rank_value if rank_value is not None else -1}" data-market="{research_market(r["city"])}" data-supplier="{esc("|".join(tags))}" data-commercial="{esc(commercial)}" data-commercial-topics="{esc("|".join(topics))}" data-contact-roles="{esc("|".join(roles))}" data-contact="{"route" if has_contact else ""}" data-search="{esc(search)}" data-href="{esc(href)}"{coord}{freshness}{export_attrs}>'
                f'<div class="lc-card-top"><time datetime="{esc(r["source_date"])}" title="Source milestone date">Source: {esc(r["source_date"])}</time><span class="lc-chip">{esc(lifecycle_stage(r))}</span></div>'
                f'<h3>{link(project_path(r),r["company"])}</h3><p class="lc-card-title">{esc(r["title"])}</p>'
                + photo +
                f'<p class="lc-location">{esc(r["city"])} · {esc(lifecycle_industry(r))}</p><p class="lc-commercial"><strong>Commercial status:</strong> {esc(commercial)}</p>{financial}'
                + supplier_tag_markup(tags) + change + detail_link + f'<p class="lc-summary">{esc(r["scope"])}</p>'
                + (f'<p class="lc-commercial-extra"><strong>Research direction:</strong> {esc("; ".join(topics[1:]))}</p>' if len(topics) > 1 else "")
                + f'<p class="lc-note"><strong>Contact role:</strong> {esc("; ".join(roles) if roles else "Not verified")}</p>'
                + (f'<p class="lc-next-action"><strong>Next action:</strong> {esc(r["supplier_follow_up"])}</p>' if r.get("supplier_follow_up") and r["id"] in release_ids else '<p class="lc-next-action"><strong>Next action:</strong> Check the next documented milestone and procurement route.</p>')
                + '<details><summary>Quick details</summary>'
                f'<p><strong>Recorded stage:</strong> {esc(r.get("stage"))}</p><p><strong>Contact:</strong> {contact}</p>'
                + financial_note
                + lifecycle_timeline(r) + '</details>'
                f'<a class="lc-action" href="{esc(href)}">View project profile →</a></article>')
    def dossier_card(r):
        markup = render_card(r).replace('data-kind="dossier"', 'data-kind="published" data-detailed="true"', 1)
        tags = supplier_tags(r["title"] + " " + r["markdown"])
        markup = markup.replace('data-kind="published"', 'data-kind="published" data-commercial="Detailed research — verify purchasing" data-supplier="' + esc("|".join(tags)) + '"', 1)
        return markup.replace('<p class="lc-location">', photo_markup(r["id"], photo_root, r) + supplier_tag_markup(tags) + '<p class="lc-location">', 1)
    def tracking_card(r):
        search = " ".join((r["id"],r["name"],r["location"]))
        return (f'<article class="lc-card lc-tracking" data-kind="tracking" data-commercial="Tracking only" data-industry="Unclassified"'
                f' data-location="{esc(r["location"])}" data-market="{research_market(r["location"])}" data-stage="Tracking / verification pending"'
                f' data-date="" data-name="{esc(r["name"])}" data-value="-1" data-search="{esc(search)}">'
                f'<div class="lc-card-top"><span>{esc(r["id"])}</span><span class="lc-chip">Tracking only</span></div>'
                f'<h3>{esc(r["name"])}</h3><p class="lc-location">{esc(r["location"])}</p>'
                '<p class="lc-note">Project identity, current status and commercial details await publication review.</p>'
                '<details><summary>Tracking details</summary><p>This entry is part of the research register. No verified milestone, investment, contact or live procurement package is asserted here. A published brief may exist separately until identities are reconciled.</p></details></article>')
    return controls + '<div id="lc-cards" class="lc-cards">' + "".join(card(r) for r in items) + "".join(dossier_card(r) for r in standalone_dossiers) + "".join(tracking_card(r) for r in tracking) + '</div><div class="lc-load-controls" id="lc-load-controls" hidden><button id="lc-load-more" type="button">Show more projects</button><a href="#lc-count">Back to filters</a></div></section><script defer src="/lifecycle-dashboard.js?v=20261217-intelligence-first"></script>'


# Keep existing SEO destinations and use the same matching logic as their landing pages.
INDUSTRY_GROUPS = (
    ("Manufacturing & industrial equipment", ("manufacturing", "metal-fabrication", "precision-machining", "factory-automation", "equipment", "automotive", "food-processing")),
    ("Building systems & specialist trades", ("construction", "hvac", "electrical", "security", "standby-power", "healthcare")),
    ("Water, civil & transportation", ("water-treatment", "pumping-stations", "watermain-construction", "stormwater-drainage", "roads-bridges", "rail-transit")),
    ("Energy & utilities", ("energy", "nuclear", "solar", "transmission", "battery-storage")),
    ("Mining & quarry services", ("mining",)),
)
CITY_GROUPS = (
    ("Toronto, Peel & Halton", ("toronto", "brampton", "mississauga", "oakville", "milton", "burlington")),
    ("York & Durham", ("vaughan", "markham", "richmond-hill", "aurora", "newmarket", "oshawa", "pickering")),
    ("Hamilton, Niagara & Grand River", ("hamilton", "niagara-falls", "st-catharines", "brantford", "guelph", "cambridge", "kitchener", "waterloo")),
    ("Other Ontario markets", ("orillia", "peterborough", "ottawa", "kingston", "london", "st-thomas", "windsor", "sault-ste-marie", "thunder-bay")),
)


def market_hub(rows, historical_rows):
    """Navigation counts are research briefs, not projects, tenders or market size."""
    def group_cards(groups, catalog, kind):
        flat = [key for _, keys in groups for key in keys]
        if len(flat) != len(set(flat)) or set(flat) != set(catalog):
            raise ValueError("Research hub groups must cover every destination exactly once: " + kind)
        result = []
        for label, keys in groups:
            entries = []
            for key in keys:
                if kind == "industries":
                    title, audience, _, terms = catalog[key]
                    def matches_market(r):
                        return sector_matches(r, key, terms)
                    description = audience
                else:
                    title = catalog[key][0]
                    def matches_market(r):
                        return r["city"].casefold() == title.casefold()
                    description = "Local project research"
                current = sum(matches_market(r) for r in rows)
                historical = sum(matches_market(r) for r in historical_rows)
                counts = f"{current} current board briefs · {historical} archived briefs"
                entries.append(
                    '<li><a class="market-nav-card" href="/' + kind + '/' + esc(key) + '.html">'
                    '<strong>' + esc(title) + '</strong><span>' + esc(description) + '</span>'
                    '<small>' + esc(counts) + '</small></a></li>')
            result.append('<section class="market-nav-group"><h3>' + esc(label) + '</h3><ul class="market-nav-grid">' + "".join(entries) + '</ul></section>')
        return "".join(result)
    return (
        '<nav class="market-jump" aria-label="Research directory sections"><a href="#browse-industry">Browse industries</a>'
        '<a href="#browse-city">Browse cities</a><a href="#research-guides">Research guides</a>'
        '<a href="#current-research">Current research</a></nav>'
        '<p class="lc-note">Counts refer to published research briefs, not unique projects or open orders. '
        'One brief may appear under several industries; archived records may be historical or closed. '
        'City counts use the recorded municipality only. A zero count does not establish absence of projects.</p>'
        '<section id="browse-industry"><h2>Browse by industry · ' + str(len(SECTORS)) + ' specialist categories</h2>'
        + group_cards(INDUSTRY_GROUPS, SECTORS, "industries") + '</section>'
        '<section id="browse-city"><h2>Browse by city · ' + str(len(CITIES)) + ' Ontario markets</h2>'
        + group_cards(CITY_GROUPS, CITIES, "cities") + '</section>'
    )


def organization_directory(rows, active_ids, release_ids):
    """Public brief labels, not a legal-entity register or asserted buyer list."""
    groups = {}
    seen = set()
    unknown = {"unknown", "not confirmed", "tenant/operator not confirmed", "not identified", "not disclosed", "none", "n/a"}
    for row in rows:
        name = " ".join(str(row.get("company") or "").split())
        if not name or name.casefold() in unknown or row["id"] in seen:
            continue
        seen.add(row["id"])
        # Preserve exact compound names and legal suffixes; do not infer aliases or split parties.
        groups.setdefault(name, []).append(row)
    rendered = []
    for name, records in sorted(groups.items(), key=lambda item: (item[0].casefold(), item[0])):
        records.sort(key=lambda row: (row["source_date"], row["id"]), reverse=True)
        cities = sorted({row["city"] for row in records if row.get("city")}, key=str.casefold)
        current = sum(row["id"] in active_ids for row in records)
        items = []
        for row in records:
            roles = contact_roles(row, release_ids)
            route = ""
            if roles:
                route = ('<p><strong>Described inquiry role:</strong> ' + esc("; ".join(roles))
                         + ' · ' + evidence(row.get("contact_source_url"), "Public contact source")
                         + '. Buyer authority not established.</p>')
            follow = row.get("supplier_follow_up") if row["id"] in release_ids else ""
            status = "Current board selection — confirm status" if row["id"] in active_ids else "Historical / lifecycle research — confirm status"
            items.append('<li class="org-record"><h3>' + link(project_path(row), row["title"]) + '</h3>'
                         '<p>' + esc(row["city"]) + ' · Source ' + esc(row["source_date"]) + '</p>'
                         '<p><strong>Recorded stage:</strong> ' + esc(row.get("stage") or "Not established") + '</p>'
                         '<p class="lc-note">' + esc(status) + '</p>' + route
                         + ('<p><strong>Supplier follow-up:</strong> ' + esc(follow) + '</p>' if follow else "")
                         + '<p>' + evidence(row["source_url"], "Original project evidence") + '</p></li>')
        rendered.append('<details class="org-group"><summary><strong>' + esc(name) + '</strong>'
                        '<span>' + esc(str(len(records)) + " dated brief(s) · " + str(current) + " in current board selection") + '</span>'
                        '<small>' + esc("; ".join(cities)) + '</small></summary><ul class="org-records">' + "".join(items) + '</ul></details>')
    return ('<p class="seo-eyebrow">SOURCE-LINKED ORGANIZATION RESEARCH</p>'
            '<h1>Ontario company and public buyer research</h1>'
            '<p class="seo-lead">Find organizations named in published project research and follow their recorded investments, procurement notices and milestones.</p>'
            '<p class="seo-notice">Names are taken from the approved project briefs. A label may name several parties, a regulator, a consultant or an applicant. '
            'These are not reconciled legal identities or verified buyers. Current-board counts are not open-tender counts. Dates describe source evidence, not current purchasing authority.</p>'
            '<p><strong>' + str(len(groups)) + '</strong> distinct published organization labels · <strong>' + str(len(seen)) + '</strong> associated dated briefs.</p>'
            '<div id="org-search-wrap" hidden><label for="org-search">Search organization, project, municipality or recorded role</label>'
            '<input id="org-search" type="search" placeholder="e.g. Metrolinx, pumps, Brampton" autocomplete="off">'
            '<p id="org-results" role="status" aria-live="polite"></p></div>'
            '<div id="org-groups">' + "".join(rendered) + '</div>'
            '<p>' + link("opportunities.html", "Check the current procurement board") + ' · ' + link("project-lifecycles.html", "Explore project lifecycles") + '</p>'
            '<script defer src="/organization-directory.js"></script>')


def inquiry_cta():
    return ('<aside class="seo-card profile-inquiry" aria-label="Tailored project research">'
            '<h2>Need research relevant to your business?</h2>'
            '<p>Tell us what you supply and where you operate. Request a tailored sample or discuss a project research question.</p>'
            '<p>' + link("request-sample.html", "Request a tailored sample") + ' · '
            + link("services.html", "Explore research services") + '</p></aside>')


def credibility_body():
    return ('<p class="seo-eyebrow">ABOUT COMINTEL</p><h1>Source-linked commercial intelligence for Ontario suppliers</h1>'
            '<p class="seo-lead">ComIntel helps contractors, equipment suppliers and business-development teams explore commercial and industrial projects, from early planning and investment to procurement, construction and operation.</p>'
            '<div class="seo-grid"><section class="seo-card"><h2>Evidence before conclusions</h2><p>Public research links to the source and records its date. AI-assisted research organizes the evidence; the original issuer remains the authority for current status.</p></section>'
            '<section class="seo-card"><h2>Useful commercial context</h2><p>Research distinguishes published procurement notices, early project signals and historical milestones. Financial amounts are qualified by what the source reports; they are not automatically available purchasing budgets.</p></section>'
            '<section class="seo-card"><h2>Contact information with limits</h2><p>Where published, business inquiry roles are described. A general, regulatory or planning contact is not necessarily a buyer. Verify the relevant route before contacting an organization.</p></section></div>'
            '<h2>Explore the evidence yourself</h2><p>' + link("project-lifecycles.html", "Project lifecycles") + ' · '
            + link("opportunities.html", "Procurement board") + ' · ' + link("request-sample.html", "Free sample report") + '</p>'
            '<h2>Get in touch</h2><p>Questions about research coverage or a correction? Email <a href="mailto:info@comintel.ca">info@comintel.ca</a>.</p>'
            + inquiry_cta())


def services_body():
    return ('<p class="seo-eyebrow">COMMERCIAL RESEARCH SERVICES</p><h1>Find research relevant to your products and services</h1>'
            '<p class="seo-lead">Explore the public research tools and discuss a tailored research question with ComIntel.</p>'
            '<div class="seo-grid"><section class="seo-card"><h2>Current procurement research</h2><p>Find published procurement notices and inspect the issuer, deadlines and eligibility before acting.</p><p>' + link("opportunities.html", "Browse the procurement board") + '</p></section>'
            '<section class="seo-card"><h2>Early-stage project intelligence</h2><p>Follow investment, design, approvals and construction milestones. Potential requirements remain research signals until verified.</p><p>' + link("project-lifecycles.html", "Explore project lifecycles") + '</p></section>'
            '<section class="seo-card"><h2>Industry and market discovery</h2><p>Explore source-linked research by equipment, specialist trade, industry and Ontario municipality.</p><p>' + link("research.html", "Browse industries and cities") + '</p></section>'
            '<section class="seo-card"><h2>Company and public organization research</h2><p>Find organizations named in approved project briefs, with dated associations and qualified inquiry roles.</p><p>' + link("organizations.html", "Browse organization research") + '</p></section></div>'
            '<h2>Discuss a tailored research question</h2><p>Share the products or services you supply, your target market and the type of intelligence you need. We can discuss relevant research and available evidence; coverage and outcomes depend on source availability.</p>'
            + inquiry_cta())


def render_homepage_snapshot(out, current_rows, lifecycle_rows, dossiers, master_stats, today, publication_events=None):
    """Assemble a dated, crawlable initial view from exactly the approved public corpus."""
    path = out / "index.html"
    if not path.is_file():
        return
    page_html = path.read_text(encoding="utf-8")
    count_anchor = '<!-- PUBLIC RESEARCH COUNTS -->'
    initial_anchor = '<!-- INITIAL APPROVED RECORDS -->'
    # Older fixtures and downstream users can generate the research pages independently.
    if count_anchor not in page_html and initial_anchor not in page_html:
        return
    if page_html.count(count_anchor) != 1 or page_html.count(initial_anchor) != 1:
        raise ValueError("Homepage snapshot placeholders missing or duplicated")
    published = len(lifecycle_items(lifecycle_rows)) + len(dossiers)
    counts = [
        (master_stats[0], "Registered project identities") if master_stats is not None else None,
        (published, "Published lifecycle research records"),
        (len(dossiers), "Detailed investigations"),
    ]
    metrics = '<div class="home-research-stats" aria-label="Published research coverage">' + "".join(
        '<div><strong>' + str(n) + '</strong><span>' + esc(label) + '</span></div>'
        for n, label in (x for x in counts if x is not None)) + '</div>'
    metrics += '<p class="home-snapshot-note">Research coverage as assembled on ' + esc(today.isoformat()) + ' (Ontario date). These are not counts of open bids.</p>'
    if "home-intelligence-search" in page_html:
        metrics = ""  # Homepage is commercial intelligence, not a database dashboard.
    selected = sorted(current_rows, key=lambda r: (r["source_date"], r["id"]), reverse=True)[:6]
    intro = '<p class="home-snapshot-note" data-initial-research>Published procurement snapshot · ' + esc(today.isoformat()) + '. Confirm deadlines and eligibility with the issuer.</p>'
    entries = []
    for row in selected:
        entries.append('<article class="op-card home-initial-card"><div class="op-card-content">'
                       '<p class="op-card-city">' + esc(row["city"]) + ' · Source ' + esc(row["source_date"]) + '</p>'
                       '<h3>' + link(project_path(row), row["title"]) + '</h3>'
                       '<p class="op-card-scope">' + esc(row.get("stage") or "Recorded stage unconfirmed") + '</p>'
                       + ('<p><strong>Recorded deadline:</strong> ' + esc(row["bid_deadline"]) + '</p>' if row.get("bid_deadline") else "")
                       + '<p class="op-card-scope">' + esc(row["scope"]) + '</p>'
                       '<p>' + evidence(row["source_url"], "Original issuer notice") + '</p></div></article>')
    if not selected:
        intro += '<p>No eligible procurement records in this assembled snapshot. Browse project lifecycles for earlier-stage research.</p>'
    # A dated fallback remains truthful even if the live feed or JavaScript fails.
    update_anchor = '<!-- INITIAL LIFECYCLE UPDATES -->'
    if update_anchor in page_html:
        events = sorted((publication_events or {}).values(),
                        key=lambda e: dt.datetime.fromisoformat(e["published_at"].replace("Z", "+00:00")),
                        reverse=True)[:6]
        updates = []
        for event in events:
            stamp = dt.datetime.fromisoformat(event["published_at"].replace("Z", "+00:00"))
            date = stamp.astimezone(ZoneInfo("America/Toronto")).date().isoformat()
            label = "New project" if event["kind"] == "new" else "Project update"
            updates.append(f'<article class="lc-home-card"><h3><a href="{esc(event["href"])}">{esc(event["company"])}</a></h3>'
                           f'<p>{esc(label)} — {esc(event["summary"])}</p>'
                           f'<time datetime="{esc(event["published_at"])}">Published {date}</time></article>')
        page_html = page_html.replace(update_anchor, "".join(updates) or '<p>No published updates in this snapshot. Browse the project directory below.</p>')
    # The procurement board and full lifecycle corpus are intentionally separate.
    page_html = page_html.replace("<!-- FULL LIFECYCLE COUNT -->", str(published))
    page_html = page_html.replace("<!-- FULL DOSSIER COUNT -->", str(len(dossiers)))
    path.write_text(page_html.replace(count_anchor, metrics).replace(initial_anchor, intro + "".join(entries)), encoding="utf-8")
    print(f"Homepage snapshot: {len(selected)} initial procurement briefs; {published} published lifecycle research records.")


def generate(out, today=None):
    validate_publication()
    today = today or dt.datetime.now(ZoneInfo("America/Toronto")).date()
    feed = json.loads((ROOT/"data/opportunities.json").read_text(encoding="utf-8"))
    rows = active_rows(feed,today)
    active_ids = {r["id"] for r in rows}
    # Only current publication and explicitly approved retained snapshots.
    archive_rows = project_rows(feed, today, ROOT.parent / "editorial/project_archive")
    historical_rows = [r for r in archive_rows if r["id"] not in active_ids]
    out.mkdir(parents=True, exist_ok=True)
    write_photo_map(archive_rows, out)
    dashboard_asset = Path(__file__).resolve().parent / "lifecycle-dashboard.js"
    (out / dashboard_asset.name).write_bytes(dashboard_asset.read_bytes())
    for name in ("research-briefing.js", "research-briefing.css", "organization-directory.js", "comintel-logo.webp"):
        asset = dashboard_asset.with_name(name)
        (out / name).write_bytes(asset.read_bytes())
    urls = ["", "opportunities.html"]
    def write(path, title, desc, body, crumbs):
        target=out/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(page(path,title,desc,body,crumbs),encoding="utf-8")
        urls.append(path)
    sample_form = '''<form class="sample-form" id="sample-form" novalidate method="post">
          <p class="form-overline">SAMPLE REPORT REQUEST</p>
          <h3>What are you looking for?</h3>
          <label for="lead-email">Work email *</label>
          <input id="lead-email" name="email" type="email" required autocomplete="email" placeholder="name@yourcompany.com" maxlength="254">
          <label for="lead-company">Company name (optional)</label>
          <input id="lead-company" name="company" type="text" autocomplete="organization" maxlength="120" placeholder="Your company">
          <label for="lead-products">Products or services (optional)</label>
          <input id="lead-products" name="products" type="text" maxlength="240" placeholder="e.g. pumps, switchgear, industrial HVAC">
          <label for="lead-sector">Your business</label>
          <select id="lead-sector" name="sector"><option value="General commercial intelligence">Select a sector</option><option>Industrial equipment</option><option>HVAC / mechanical</option><option>Electrical</option><option>Security / fire systems</option><option>Insurance</option><option>Facility services</option><option>Other</option></select>
          <label for="lead-market">Area of interest</label>
          <select id="lead-market" name="market"><option>Southern Ontario</option><option>Toronto</option><option>Peel Region</option><option>Halton Region</option><option>York Region</option><option>Durham Region</option><option>Waterloo Region</option><option>Hamilton</option></select>
          <label for="lead-intelligence">Intelligence required</label>
          <select id="lead-intelligence" name="intelligence"><option>General sample</option><option>Open tenders</option><option>Upcoming projects</option><option>Company expansion intelligence</option><option>Equipment procurement research</option></select>
          <p class="form-disclosure">Your email draft is for this business inquiry. No automatic mailing-list signup or account is created.</p>
          <button class="btn btn-main submit-btn" type="submit" disabled>Prepare email request <span aria-hidden="true">↗</span></button>
          <p id="request-feedback" class="feedback" role="status" aria-live="polite"></p>
          <div id="request-draft" hidden><label for="request-message">Prepared request (copy if your email app does not open)</label><textarea id="request-message" rows="8" readonly></textarea><button type="button" id="request-copy">Copy request text</button></div><p class="form-disclosure">This opens an email draft in your email app; please press Send there. The website does not automatically store your address or send a download. If your email app does not open, copy the prepared request and send it to info@comintel.ca.</p>
        <noscript><p>JavaScript is disabled. Use the direct email link instead.</p></noscript></form>'''
    examples = lifecycle_items(archive_rows)
    example = ('<div class="seo-card"><p class="seo-eyebrow">PUBLISHED EXAMPLE · ' + esc(examples[0]["source_date"]) + '</p><h3>' + esc(examples[0]["company"]) + '</h3><p>' + esc(examples[0]["title"]) + ' · ' + esc(examples[0]["city"]) + '</p><p>' + esc(examples[0]["scope"]) + '</p><p>' + link(project_path(examples[0]),"Open example project profile") + '</p></div>' if examples else '<p>' + link("project-lifecycles.html","Browse available project profiles") + '</p>')
    free_sample = generate_sample(archive_rows, out, project_path, {r["id"] for r in feed["records"]})
    if free_sample:
        urls.append("sample-intelligence-report.html")
    sample_body = '<p class="seo-eyebrow">COMINTEL · SAMPLE RESEARCH</p><h1>Request a sample report</h1><p class="seo-lead">See the research before you request a tailored sample. Tell us your business and market so we can discuss relevant Ontario projects.</p><div class="sample-page-grid"><section>' + free_sample + '<h2>Preview our research</h2>' + example + '<p>Published examples are dated research, not guaranteed open purchasing opportunities.</p><p class="sample-direct">Prefer email? <a href="mailto:info@comintel.ca?subject=ComIntel%20sample%20report%20request">Email info@comintel.ca directly</a>, or copy the address into your webmail.</p></section><section aria-label="Sample report request">' + sample_form + '</section></div><script src="/app.js" defer></script>'
    write("request-sample.html","Request a ComIntel sample report","Download a free dated Ontario project intelligence sample and request tailored research by email.",sample_body,[("","Home"),("request-sample.html","Request sample")])
    write("about.html", "About ComIntel — Ontario Commercial Intelligence", "Learn how ComIntel organizes source-linked Ontario industrial and commercial research, qualifies evidence and presents supplier inquiry roles.", credibility_body(), [("", "Home"), ("about.html", "About ComIntel")])
    write("services.html", "Commercial Project Research Services", "Explore Ontario procurement, early-stage projects, industry and organization research and request a tailored sample.", services_body(), [("", "Home"), ("services.html", "Research services")])
    sector_links = "".join("<li>"+link("industries/"+key+".html",v[0])+"</li>" for key,v in SECTORS.items())
    city_links = "".join("<li>"+link("cities/"+key+".html",v[0]+" project research")+"</li>" for key,v in CITIES.items())
    guide_links = "".join("<li>"+link("guides/"+key+".html",v[0])+"</li>" for key,v in GUIDES.items())
    for key,(title,description,sections,sources) in GUIDES.items():
        path="guides/"+key+".html"
        sections_html="".join("<h2>"+esc(heading)+"</h2><p>"+esc(paragraph)+"</p>" for heading,paragraph in sections)
        source_html="".join('<li><a href="'+esc(url)+'" rel="noopener noreferrer">'+esc(label)+'</a></li>' for label,url in sources)
        body='<p class="seo-eyebrow">COMINTEL RESEARCH GUIDE</p><h1>'+esc(title)+'</h1><p class="seo-lead">'+esc(description)+'</p>'+sections_html+'<h2>Official references</h2><ul>'+source_html+'</ul><h2>Related research guides</h2><ul class="seo-links">'+guide_links+'</ul><p>'+link("opportunities.html","Browse current Ontario opportunities")+'</p>'
        write(path,title,description,body,[("","Home"),("research.html","Research directory"),(path,title)])
    hub = '<p class="seo-eyebrow">AI-ASSISTED ONTARIO PROJECT INTELLIGENCE</p><h1>Ontario industrial and commercial project directory</h1><p class="seo-lead">ComIntel uses AI-assisted research and human source review to organize Ontario factory expansions, industrial construction, commercial developments and infrastructure projects. Compare source-linked milestones, project stage, and possible supplier relevance; verify current status with the original authority before acting.</p><h2>Find industrial projects and procurement signals</h2><p>Use this industrial project list to identify factory expansions, facility upgrades and infrastructure investments across Southern Ontario. Browse by city or industry below, then review individual project records for source dates, documented scope and next steps.</p><p>' + link("opportunities.html","Browse current Ontario opportunities") + ' · ' + link("project-lifecycles.html","Track project lifecycles") + ' · ' + link("organizations.html","Research companies and public organizations") + '</p><h2>How AI-assisted project research works</h2><p>We connect available planning, investment, regulatory and procurement records to help make project lifecycles easier to follow. AI-supported analysis is not proof of an award, buyer, opening date or purchasing package. We distinguish documented facts from hypotheses and unresolved questions.</p><h2>Explore project lifecycles</h2><p>Review named investments, project stages, available public business contacts and documented equipment requirements. Potential supplier needs are not confirmed open contracts.</p><p>' + link("project-lifecycles.html","Browse Ontario project lifecycles") + ' · ' + link("request-sample.html","Request a sample report") + '</p>' + market_hub(rows, historical_rows) + '<h2 id="research-guides">Practical supplier research guides</h2><ul class="seo-links">'+guide_links+'</ul><h2 id="current-research">Current approved project briefs</h2>'+cards(rows)
    hub += '<h2>Historical project research</h2><p>' + link("project-archive.html","Browse the dated project archive") + '</p>'
    write("research.html","Ontario Industrial & Commercial Project Directory","Find Ontario industrial construction, factory expansions and infrastructure projects. Browse source-linked project stages, locations and supplier research.",hub,[("","Home"),("research.html","Research directory")])
    for key,(title,audience,guide,terms) in SECTORS.items():
        path="industries/"+key+".html"
        matched=[r for r in rows if sector_matches(r,key,terms)]
        archived = [r for r in historical_rows if sector_matches(r,key,terms)]
        market_content = mining_research(matched, archived) if key == "mining" else market_research(matched, archived, trade=True)
        market_content += specialist_supplier_context(key)
        body=f'<p class="seo-eyebrow">INDUSTRY RESEARCH</p><h1>{esc(title)}</h1><p class="seo-lead">For {esc(audience.lower())}. {esc(guide)}</p><h2>How to qualify a project</h2><p>Check the original notice, publication date and project stage. Confirm the buyer, procurement route and whether a relevant package remains open. The records below are keyword-matched research signals, not confirmed sales leads.</p>{market_content}<p>{link("project-lifecycles.html","Explore longer-term project lifecycles")} · {link("project-archive.html","Browse historical project records")}</p><p>{link("opportunities.html","Explore the full opportunity map")} · {link("request-sample.html","Request a sample report")}</p><h2>Research guides</h2><ul class="seo-links">{guide_links}</ul><h2>Explore by city</h2><ul class="seo-links">{city_links}</ul>'
        write(path,title,guide,body,[("","Home"),("research.html","Research directory"),(path,audience)])
    for key,(city,guide) in CITIES.items():
        path="cities/"+key+".html"
        title=city+" commercial and industrial project leads"
        matched=[r for r in rows if r["city"].casefold()==city.casefold()]
        archived = [r for r in historical_rows if r["city"].casefold() == city.casefold()]
        body=f'<p class="seo-eyebrow">ONTARIO MUNICIPAL RESEARCH</p><h1>{esc(title)}</h1><p class="seo-lead">{esc(guide)}</p><h2>What we research in {esc(city)}</h2><p>ComIntel reviews public commercial and industrial records where available, including relevant development, permit, procurement and regulatory notices. Coverage depends on source availability; this is not a comprehensive list of every active project.</p>{market_research(matched, archived)}<p>{link("project-lifecycles.html","Explore longer-term project lifecycles")} · {link("project-archive.html","Browse historical project records")}</p><p>{link("opportunities.html","Explore the full opportunity map")} · {link("request-sample.html","Request a sample report")}</p><h2>Research guides</h2><ul class="seo-links">{guide_links}</ul><h2>Research by trade</h2><ul class="seo-links">{sector_links}</ul>'
        if key == "mississauga":
            featured_ids = (
                "feddev-peel-20261204:piston-automotive",
                "feddev-peel-20261204:mtd-metro",
                "ontario-ero:026-1250",
            )
            local = {r["id"]: r for r in archive_rows if r["city"].casefold() == key}
            profiles = []
            for record_id in featured_ids:
                if record_id not in local:
                    continue
                r = local[record_id]
                profiles.append(
                    f'<article class="seo-card"><h3>{link(project_path(r), r["company"] + " — " + r["title"])}</h3>'
                    f'<p>{esc(r["address"])}</p><p>{esc(r["scope"])}</p>'
                    f'<p>{esc(r["source_date"])} · {esc(r["stage"])}</p></article>'
                )
            if profiles:
                section = ('<h2>Mississauga industrial construction and plant expansions</h2>'
                           '<p>Follow facility announcements, factory upgrades and regulatory applications. '
                           'Each profile links to the public record behind the milestone.</p>'
                           '<div class="seo-grid">' + "".join(profiles) + '</div>')
                body = body.replace("<h2>What we research", section + "<h2>What we research", 1)
        write(path,title,guide,body,[("","Home"),("research.html","Research directory"),(path,city)])
    archive_body = '<p class="seo-eyebrow">DATED ONTARIO RESEARCH</p><h1>Ontario project research archive</h1><p>Historical source-linked records, not a list of open bids or current supplier opportunities. Dates and stages refer to the original research; verify current status before acting.</p><h2>Historical project briefs</h2>' + (cards(historical_rows) if historical_rows else "<p>No historical records currently approved for display.</p>") + '<p>' + link("opportunities.html","Browse current opportunities") + '</p>'
    write("project-archive.html","Ontario industrial and commercial project research archive","Browse historical, source-linked Ontario industrial and commercial project intelligence. Archived research does not indicate open bids or current buying activity.",archive_body,[("","Home"),("research.html","Research directory"),("project-archive.html","Project archive")])
    release_ids = {r["id"] for r in feed["records"]}
    lifecycle_contact_ids = release_ids | LIFECYCLE_ARCHIVE_CONTACT_IDS
    write("organizations.html", "Ontario Company and Public Buyer Research", "Explore organizations named in Ontario commercial and industrial project briefs, recorded milestones, original sources and published inquiry roles.", organization_directory(archive_rows, active_ids, lifecycle_contact_ids), [("", "Home"), ("research.html", "Research directory"), ("organizations.html", "Organization research")])
    # Apply the existing editorial map corrections only to exact record/site matches.
    # A stale override or an explicit unmapped decision never produces a pin.
    override_file = ROOT / "data/opportunity-map-overrides.json"
    overrides = json.loads(override_file.read_text(encoding="utf-8")).get("records", {}) if override_file.is_file() else {}
    lifecycle_rows = []
    for original in archive_rows:
        r = dict(original)
        override = overrides.get(r["id"])
        if override:
            r.pop("map_latitude", None)
            r.pop("map_longitude", None)
            r["map_precision"] = "unmapped"
            if (override.get("expected_address") == r.get("address") and
                override.get("expected_city") == r.get("city") and
                str(override.get("map_source_url","")).startswith("https://") and
                override.get("map_note") and override.get("map_precision") in {"address","site_vicinity","municipality"}):
                for key in ("map_latitude","map_longitude","map_precision"):
                    r[key] = override.get(key)
        lifecycle_rows.append(r)
    tracking = load_tracking_index(ROOT.parent / "editorial/lifecycle-tracking-index.json")
    tracking, public_ids, master_stats = reconcile_directory(
        tracking, lifecycle_rows, ROOT.parent / "editorial/lifecycle-master-register.json")
    publication_events = lifecycle_publication_events(ROOT / "data/lifecycle-publication-events.json", lifecycle_items(lifecycle_rows), public_ids)
    (out / "lifecycle-publication-events.json").write_text(json.dumps(list(publication_events.values()), ensure_ascii=False), encoding="utf-8")
    # Curated linked dossiers are released independently of the live tender feed.
    dossiers = load_dossiers(linked_root=ROOT, today=today)
    render_homepage_snapshot(out, rows, lifecycle_rows, dossiers, master_stats, today, publication_events)
    iaac_existing_updates = load_existing_updates(ROOT, today)
    if any(key.startswith("lifecycle:") and key not in {r["id"] for r in lifecycle_items(lifecycle_rows)} for key in iaac_existing_updates):
        raise ValueError("IAAC update references an unknown lifecycle brief")
    linked_dossiers = {r["record_id"]: r for r in dossiers if r.get("record_id")}
    published_records = {r["id"] for r in lifecycle_items(lifecycle_rows)}
    for record_id, dossier in linked_dossiers.items():
        if record_id not in published_records or public_ids.get(record_id) != dossier["lc_id"]:
            raise ValueError("Unreconciled detailed research: " + dossier["id"])
    for dossier in dossiers:
        write(dossier["path"], dossier["title"] + " — detailed project research", "Detailed Ontario project lifecycle research: " + dossier["title"], render_profile(dossier).replace("</h1>", "</h1>" + photo_markup(dossier["id"], out, dossier), 1) + inquiry_cta(), [("","Home"),("project-lifecycles.html","Project lifecycles"),(dossier["path"],dossier["title"])])
    lifecycle_body = '<p class="seo-eyebrow">AI-ASSISTED ONTARIO INDUSTRIAL &amp; COMMERCIAL INTELLIGENCE</p><h1>Ontario project lifecycle intelligence</h1><p class="seo-lead">ComIntel combines AI-assisted research with source review to organize named commercial and industrial investments, documented project stages, available business contacts and supplier follow-up questions. Follow projects from planning through construction and operations; dates represent source milestones, not necessarily recent changes.</p><p>' + link("opportunities.html","Live procurement") + ' · ' + link("project-archive.html","All dated research and past tenders") + '</p><h2>Latest project updates first</h2><p>New and updated projects are prioritized for 72 hours after publication; remaining projects are ordered by source milestone. Tracking entries remain searchable; a routine review does not make a project new.</p>' + lifecycle_dossiers(lifecycle_rows, lifecycle_contact_ids, today, tracking, public_ids, master_stats, publication_events, dossiers, out)
    write("project-lifecycles.html","AI-assisted Ontario industrial and commercial project lifecycle research","Explore source-reviewed Ontario industrial and commercial project lifecycles, planning and investment milestones, public business contacts and possible supplier follow-up. Not all projects have open bids.",lifecycle_body,[("","Home"),("project-lifecycles.html","Project lifecycles")])
    lifecycle_ids = {r["id"] for r in lifecycle_items(archive_rows)}
    for r in archive_rows:
        path=project_path(r)
        title=(r.get("company")+" — " if r.get("company") else "")+r["title"]+" — "+r["city"]
        facts=[("Source date",r["source_date"]),("Stage",r.get("stage")),("Organization mentioned",r.get("company")),("Project address",r.get("address")),("Public contact",r.get("public_contact") if r["id"] in release_ids and r.get("contact_source_url") else None),("Bid deadline",r.get("bid_deadline") if r["id"] in active_ids else None),("Supplier follow-up",r.get("supplier_follow_up") if r["id"] in release_ids else None),("Equipment signal",r.get("equipment_quantity_summary")),("Procurement value",r.get("procurement_value_status"))]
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
        if r["id"] in release_ids and r.get("contact_source_url"):
            source += ' · <a href="' + esc(r["contact_source_url"]) + '" rel="noopener noreferrer">Public contact source</a>'
        status_notice = "Historical research: this dated project brief is outside the live procurement selection. Its deadline or stage may have changed." if r["id"] not in active_ids else "Current opportunity-board research: verify its original source and current purchasing status."
        body=f'<p class="seo-eyebrow">PUBLIC RESEARCH BRIEF · {esc(r["source_date"])}</p><h1>{esc(title)}</h1>{photo_markup(r["id"], out, r)}{supplier_summary(r, release_ids)}<p class="seo-notice">{esc(status_notice)} This is a dated research brief, not a confirmed open supplier package. Verify current status with the source before acting.</p><h2>Project information</h2><dl class="seo-facts">{dl}</dl><h2>Evidence and next steps</h2><p>{source}. Buyer authority and unawarded supplier scope are not confirmed unless explicitly supported by the source.</p><p>{link("opportunities.html","View current opportunities")} · {link("research.html","Browse industry and city research")} · {link("project-archive.html","Historical project archive")}</p>'
        if r["id"] in lifecycle_ids:
            body = lifecycle_profile(r, lifecycle_contact_ids, publication_events.get(r["id"]), photo_markup(r["id"], out, r))
            update = iaac_existing_updates.get(r["id"])
            if update:
                body += ('<section class="seo-card"><h2>IAAC research update — ' + esc(update["review_date"]) + '</h2><p>' + esc(update["source_basis"]) + '</p>' + ''.join('<h3>' + esc(heading) + '</h3>' + dossier_render_lines(lines) for heading, lines in dossier_sections(update["markdown"])) + '</section>')
        dossier = linked_dossiers.get(r["id"])
        if dossier:
            body += (f'<section class="seo-card"><h2>Detailed commercial investigation — {esc(dossier["id"])}</h2><p>{esc(dossier["summary"])}</p><p><a href="/{esc(dossier["path"])}">Read the detailed investigation, contact channels and evidence</a></p></section>')
        if r["id"] == "feddev-2026-12-04:piston-automotive":
            related = next((row for row in archive_rows
                            if row["id"] == "feddev-peel-20261204:piston-automotive"
                            and row.get("source_url") == r.get("source_url")), None)
            if related:
                body += ('<section class="seo-card"><h2>Related facility research</h2><p>'
                         'These two briefs concern the same Mississauga facility, not separate investments. '
                         + link(project_path(related), "Piston Automotive Mississauga investment profile")
                         + '</p></section>')
        body += contextual_project_links(r) + inquiry_cta()
        description = r["scope"]
        # Exact source-reviewed record; preserve its ID and canonical URL.
        if r["id"] == "ontario-ero:026-1284" and r.get("source_url") == "https://ero.ontario.ca/notice/026-1284":
            title = "Danford Construction Ltd. | Madoc Quarry Permit Renewal"
            description = ("Danford Construction's Madoc quarry water-taking renewal (ERO 026-1284): "
                           "dewatering, dust suppression and supplier implications. No open order confirmed.")
            body += ('<section class="seo-card"><h2>Danford Construction quarry water management</h2>'
                     '<p>The December 11, 2026 proposal concerns an existing water-taking permit, not a new quarry or a confirmed equipment purchase. '
                     'The proposed maximum daily volumes are 16,546,240 litres for dewatering and 80,000 litres for dust suppression. '
                     'The public consultation closes January 10, 2027; check the official notice for the current status.</p>'
                     '<p>Pump maintenance, water monitoring and dust suppression are potential supplier research areas, not verified purchasing requirements. '
                     'No named purchasing contact or unawarded equipment package has been established.</p></section>')
        write(path,title,description,body,[("","Home"),("research.html","Research directory"),(path,r["title"])])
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
