"""Format the already-public C001-C050 dossiers and expose their directory metadata."""
import datetime as dt
import html
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def inline(text):
    # Escape all source text; only http(s) links and simple bold are generated.
    parts = re.split(r'(https?://[^\s<>]+)', text)
    out = []
    for i, part in enumerate(parts):
        if i % 2:
            url = part.rstrip('.,;:)]')
            out.append('<a href="' + html.escape(url, quote=True) + '" rel="noopener noreferrer">' + html.escape(url) + '</a>' + html.escape(part[len(url):]))
        else:
            out.append(re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', html.escape(part)))
    return ''.join(out)


def sections(markdown):
    result, title, lines = [], "Research overview", []
    for line in markdown.splitlines():
        if line.startswith("# "):
            continue
        if re.match(r'^#{2,6}\s+', line):
            if any(x.strip() for x in lines):
                result.append((title, lines))
            title, lines = re.sub(r'^#{2,6}\s+', '', line), []
        else:
            lines.append(line)
    if any(x.strip() for x in lines):
        result.append((title, lines))
    return result


def render_lines(lines):
    out, i = [], 0
    while i < len(lines):
        line = lines[i].strip()
        if not line or line in ("---", "***"):
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([x.strip() for x in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) > 1 and all(re.fullmatch(r':?-{2,}:?', x) for x in rows[1]):
                rows.pop(1)
            head = ''.join('<th scope="col">' + inline(x) + '</th>' for x in rows[0])
            body = ''.join('<tr>' + ''.join('<td>' + inline(x) + '</td>' for x in row) + '</tr>' for row in rows[1:])
            out.append('<div class="dossier-table"><table><thead><tr>' + head + '</tr></thead><tbody>' + body + '</tbody></table></div>')
            continue
        match = re.match(r'^([-*+]|\d+\.)\s+(.*)', line)
        if match:
            tag = "ol" if match.group(1).endswith(".") else "ul"
            bullets = []
            while i < len(lines):
                m = re.match(r'^([-*+]|\d+\.)\s+(.*)', lines[i].strip())
                if not m or ("ol" if m.group(1).endswith(".") else "ul") != tag:
                    break
                bullets.append('<li>' + inline(m.group(2)) + '</li>')
                i += 1
            out.append('<' + tag + '>' + ''.join(bullets) + '</' + tag + '>')
            continue
        if line.startswith(">"):
            out.append('<blockquote>' + inline(line.lstrip("> ")) + '</blockquote>')
        else:
            out.append('<p>' + inline(line) + '</p>')
        i += 1
    return ''.join(out)



def load_existing_updates(root=ROOT, today=None):
    """Curated public research updates for existing URLs only."""
    path = root / "data/iaac-existing-profile-updates.json"
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != 1 or not isinstance(payload.get("updates"), list):
        raise ValueError("Invalid existing profile updates")
    result = {}
    for row in payload["updates"]:
        target = row["target"]
        if not re.fullmatch(r"(?:C[0-9]{3}|lifecycle:LC-[0-9]{3,6})", target) or target in result:
            raise ValueError("Invalid or duplicate update target")
        date = dt.date.fromisoformat(row["review_date"])
        if today is None or date <= today:
            result[target] = row
    return result

def load_dossiers(root=ROOT, *, linked_root=None, today=None):
    index = root / "original-50-projects.html"
    if not index.is_file():
        return []
    pattern = r'<tr><td>(C\d{3})</td><td><strong>(.*?)</strong></td><td>(.*?)</td><td><a href="\./(original-50/[a-z0-9-]+\.html)">'
    result = []
    for pid, title, sector, path in re.findall(pattern, index.read_text(encoding="utf-8")):
        source = (root / path).read_text(encoding="utf-8")
        match = re.search(r'<article class="profile">(.*?)</article>', source, re.S)
        if not match:
            raise ValueError("Missing dossier body: " + path)
        markdown = html.unescape(match.group(1))
        result.append(dict(id=pid, title=html.unescape(title), sector=html.unescape(sector), path=path, markdown=markdown))
    if len(result) != 50 or len({r["id"] for r in result}) != 50:
        raise ValueError("Expected 50 distinct published dossier IDs")

    # Explicitly approved second release, C051–C100 only.
    research = root.parent / "editorial/lifecycle-expansion/deep-research"
    sectors = ["Electricity transmission"] * 6 + ["Mining"] * 5 + ["Nuclear infrastructure", "District energy", "District energy", "Mining", "Manufacturing"] + ["Life sciences"] * 4 + ["Life sciences"] * 5 + ["Food manufacturing", "Pharmaceuticals", "Medical devices", "Data centres", "Industrial real estate"] + ["Industrial real estate"] + ["Water and wastewater"] * 12 + ["Pharmaceuticals", "Battery manufacturing", "Plastics manufacturing", "Food manufacturing", "Nuclear manufacturing", "Building products", "Electrical manufacturing"]
    for number, sector in zip(range(51, 101), sectors):
        pid = f"C{number:03d}"
        paths = sorted(research.glob(pid + "-*.md"))
        primary = [p for p in paths if not re.search(r'addendum|verification|supplement', p.name, re.I)]
        if not primary:
            raise ValueError("Missing approved dossier: " + pid)
        main = primary[0]
        raw = main.read_text(encoding="utf-8")
        title = re.sub(r'^#\s*' + pid + r'\s*[-—:]*\s*', '', raw.splitlines()[0]).strip()
        # Keep source evidence and commercial findings, omit editorial-only sections.
        def public_text(path):
            content = path.read_text(encoding="utf-8")
            return "\n\n".join("## " + heading + "\n" + "\n".join(lines)
                for heading, lines in sections(content)
                if not re.search(r'internal|editorial|search log|research log', heading, re.I))
        markdown = "\n\n".join(public_text(p) for p in [main] + [p for p in paths if p != main])
        result.append(dict(id=pid, title=title, sector=sector, path="detailed-projects/" + pid.lower() + ".html", markdown=markdown))
    if len(result) != 100 or len({r["id"] for r in result}) != 100:
        raise ValueError("Expected 100 distinct approved dossiers")
    # Explicitly curated, identity-linked research; never render raw internal dossiers.
    approved = (linked_root if linked_root is not None else root) / "data/linked-detailed-dossiers.json"
    if approved.is_file():
        linked = json.loads(approved.read_text(encoding="utf-8"))
        ids = [r["id"] for r in linked]
        records = [r["record_id"] for r in linked]
        if len(set(ids)) != len(ids) or len(set(records)) != len(records) or set(ids) & {r["id"] for r in result}:
            raise ValueError("Duplicate detailed research identity")
        for row in linked:
            if not re.fullmatch(r"C\d{3}", row["id"]) or row["path"] != "detailed-projects/" + row["id"].lower() + ".html" or not re.fullmatch(r"LC-\d{3}", row["lc_id"]):
                raise ValueError("Invalid linked detailed research")
        result.extend(r for r in linked if today is None or dt.date.fromisoformat(r["published_on"]) <= today)
    updates = load_existing_updates(linked_root if linked_root is not None else root, today)
    existing = {r["id"] for r in result}
    if any(key.startswith("C") and key not in existing for key in updates):
        raise ValueError("IAAC update references an unknown detailed profile")
    for row in result:
        update = updates.get(row["id"])
        if update:
            row["markdown"] += "\n\n## IAAC research update — " + update["review_date"] + "\n\n" + update["source_basis"] + "\n\n" + update["markdown"]
    return result


# Explicit source-reviewed financial summaries for exact existing dossiers.
# Never infer total project cost from arbitrary numbers or funding disclosures.
DOSSIER_FINANCIALS = {
    "C028": ("original-50/hanon-systems-woodbridge-ecompressor-plant.html", "CAD 198.75M — announced total project investment", "Includes CAD 155M direct investment and eligible indirect costs; CAD 10M federal support is not additional project value or open procurement.",
        "https://www.hanonsystems.com/En/Media/NewsDetails/396", 198750000),
    "C036": ("original-50/kakabeka-falls-hydroelectric-redevelopment.html", "CAD 519M — approved project budget", "CAD 342M spent through September 30, 2026, per OPG Q3 reporting; not a measure of uncommitted purchasing.",
        "https://www.opg.com/wp-content/uploads/2026/11/2026_Q3_OPG_PR_MDA__FS_-_FINAL_FINAL_secured.pdf", 519000000),
    "C047": ("original-50/welland-thorold-power-line-niagara.html", "CAD 311M — estimated project cost (rounded)", "Hydro One Q3 2026 estimate; excludes separate future Crowland switching station. CAD 69M incurred is not an open purchasing balance.",
        "https://www.hydroone.com/investorrelations/Reports/2026%20Q3%20HOL%20MDA.pdf", 311000000),
    "C033": ("original-50/darlington-new-nuclear-project.html", "Former CAD 7.7B Unit 1 budget — superseded", "OPG no longer expects to meet the former budget; revised estimate pending reassessment expected substantially complete by mid-2027. Includes common scope; excluded from current-value sorting.",
        "https://www.opg.com/release/opg-reports-2026-third-quarter-financial-results/", None),
    "C003": ("original-50/go-expansion.html", "CAD 714M — Aecon's reported backlog additions", "CAD 649M Q3 plus CAD 65M Q2 for Aecon's share of alliance contracts; not total programme cost or outstanding supplier spend.",
        "https://www.aecon.com/press-room/news/2026/08/27/aecon-joint-venture-executes-alliance-contracts-to-advance-go-expansion-rail-transit-project-in-ontario", None),
    "C027": ("original-50/trail-road-bess.html", "CAD 150,000 annually — community fund commitment", "Not capital cost or a supplier budget. Project capital cost remains unverified.",
        "https://www.getchargedottawa.ca/trail-road-bess", None),
    "C014": ("original-50/south-niagara-hospital.html", "CAD 3.6B — awarded DBFM contract", "Fixed-price 2023 design-build-finance-maintain award includes 30-year maintenance and service payments; not construction-only cost or remaining spend.",
        "https://www.infrastructureontario.ca/en/news-and-media/news/south-niagara-hospital/contract-awarded-for-south-niagara-hospital-project/", None),
    "C015": ("original-50/stevenson-memorial-hospital.html", "CAD 405M — redevelopment and equipment cost", "Hospital foundation August 2026 figure; CAD 174M fixed-price construction award is a separate measure, not additive. Local share CAD 80M.",
        "https://stevensonfoundation.ca/news/press-releases/why-were-raising-80-million-for-our-new-hospital/", 405000000),
    "C039": ("original-50/waasigan-transmission-line.html", "CAD 1.140B — estimated project cost", "Hydro One Q3 2026: CAD 731M capital cost to date; difference is not available supplier spend.",
        "https://www.hydroone.com/investorrelations/Reports/Hydro%20One%20Limited%203Q26%20Results.pdf", 1140000000),
    "C040": ("original-50/st-clair-transmission-line.html", "CAD 435M — revised project estimate", "Hydro One Q3 2026: CAD 314M capital cost to date. Revised estimate supersedes original CAD 471.9M; no remaining procurement amount established.",
        "https://www.hydroone.com/investorrelations/Reports/Hydro%20One%20Limited%203Q26%20Results.pdf", 435000000),
    "C037": ("original-50/rh-saunders-generating-station-refurbishment.html", "More than CAD 600M — announced refurbishment programme", "OPG May 2024 announcement for 16 units; not a current firm outturn or an open contract.",
        "https://www.opg.com/news-resources/newsroom/our-stories/story/opg-advancing-refurbishment-of-r-h-saunders-gs-ontarios-second-largest-hydro-station/", None),
    "C038": ("original-50/otto-holden-generating-station-refurbishment.html", "CAD 30M — Bird's reported overhaul project value", "Separate CAD 108M estimate for stop-log sluice-pier rehabilitation is not part of the reported overhaul value; no combined station cost established.",
        "https://www.bird.ca/project-experience/project/otto-holden-overhaul/", None),
    "C034": ("original-50/napanee-generating-station-expansion.html", "CAD 400,000/year — community fund commitment", "The approximately CAD 1.5B Atura development budget covers several projects, not this station alone. Individual capital budget unverified.",
        "https://www.aturapower.com/our-projects/natural-gas/napanee-generating-station-expansion/", None),
    "C035": ("original-50/niagara-hydrogen-centre.html", "CAD 28,070,460 — federal contribution", "Natural Resources Canada agreement CFF-A-2114; total project cost not independently established. Do not allocate the grouped Atura budget to this project.",
        "https://search.open.canada.ca/grants/record/nrcan-rncan,115-2024-2025-Q4-16668,current", None),
}


def dossier_financials(r):
    entry = DOSSIER_FINANCIALS.get(r["id"])
    if not entry:
        return "", -1
    path, label, basis, source, value = entry
    if r["path"] != path or source not in r["markdown"]:
        raise ValueError("Financial evidence does not match dossier: " + r["id"])
    markup = ('<p class="lc-value">' + html.escape(label) + '</p>'
              '<p class="lc-note">' + html.escape(basis) + ' · <a href="'
              + html.escape(source, quote=True) + '" rel="noopener noreferrer">Financial source</a></p>')
    return markup, value if value is not None else -1


def render_profile(r):
    esc = html.escape
    parts = sections(r["markdown"])
    toc = ''.join(f'<li><a href="#section-{i}">{esc(title)}</a></li>' for i,(title,_) in enumerate(parts,1))
    body = ''.join(f'<section class="seo-card" id="section-{i}"><h2>{esc(title)}</h2>{render_lines(lines)}</section>' for i,(title,lines) in enumerate(parts,1))
    return ('<style>.dossier-table{overflow-x:auto;margin:1rem 0}.dossier-table table{border-collapse:collapse;width:100%;font-size:.92rem}.dossier-table th,.dossier-table td{border:1px solid #bdcad3;padding:.65rem;text-align:left;vertical-align:top}.dossier-table th{background:#e8eef3;color:#18334a}.seo-card{margin-bottom:1rem;overflow-wrap:anywhere}.seo-card p,.seo-card li{line-height:1.65}</style>'
            f'<p class="seo-eyebrow">ONTARIO PROJECT LIFECYCLE RESEARCH · {esc(r["id"])}</p><h1>{esc(r["title"])}</h1><p class="seo-lead">{esc(r["sector"])} · Detailed research dossier</p>'
            '<p class="seo-notice">Dated research, not a confirmed open procurement. Candidate identifiers and evidence limitations are preserved.</p>'
            '<p><a href="/project-lifecycles.html">Back to project lifecycle directory</a></p>'
            '<nav class="seo-card" aria-label="Contents"><h2>Project research contents</h2><ul>' + toc + '</ul></nav>' + body)


def compact_search_text(text):
    """Equivalent index for the browser's normalized AND-of-substring-word search.

    Queries are normalized to ASCII words, then each word is checked separately.
    Repeated tokens, punctuation and token order therefore carry no search meaning.
    Preserve all unique normalized tokens (not a keyword whitelist or truncation).
    Full source text remains in the corresponding public profile.
    """
    normalized = unicodedata.normalize("NFKD", text)
    normalized = re.sub(r"[\u0300-\u036f]", "", normalized).lower()
    return " ".join(dict.fromkeys(re.findall(r"[a-z0-9]+", normalized)))


def render_card(r):
    esc = html.escape
    search = compact_search_text(" ".join((r["id"], r["title"], r["sector"], r["markdown"])))
    topics = " · ".join(title for title,_ in sections(r["markdown"]) if title != "Research overview")
    href = "/" + r["path"]
    financial, value = dossier_financials(r)
    return (f'<article class="lc-card" data-kind="dossier" data-project-id="{esc(r["id"])}" data-industry="{esc(r["sector"])}" '
            f'data-location="Ontario" data-stage="Detailed research" data-date="" data-name="{esc(r["title"])}" data-value="{value}" '
            f'data-search="{esc(search)}" data-href="{esc(href)}">'
            f'<div class="lc-card-top"><span>{esc(r["id"])}</span><span class="lc-chip">Detailed research</span></div>'
            f'<h3><a href="{esc(href)}">{esc(r["title"])}</a></h3><p class="lc-location">Ontario · {esc(r["sector"])}</p>'
            + financial + f'<p class="lc-summary">{esc(topics)}</p><a class="lc-action" href="{esc(href)}">View detailed project profile →</a></article>')
