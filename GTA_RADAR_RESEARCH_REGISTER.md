# GTA Radar — Research Register and Source Backlog
_Recorded 2026-10-24. This is the durable inventory of **all previously researched directions**, including lower-priority ideas. It is not a list of implemented APIs and does not guarantee scrape rights, feed stability, or present procurement availability._

## December 1, 2026 — restricted-source recovery rule

Follow the owner-approved source recovery policy in [GTA_RADAR_NORTH_STAR.md](GTA_RADAR_NORTH_STAR.md). A restricted dataset is a source-level hold, not a municipality-level stop. Keep all blocked municipalities in the research backlog and pursue permitted independent official sources, authorized exports and commercial open-data alternatives. Keep internal review, automation and publication permissions distinct; free public access is not automatic permission for commercial reuse. Preserve historical restrictions and evidence; do not erase them or claim new live coverage.


### November 27 daily source additions

- **Toronto Bids and CanadaBuys** run through `gta_public_procurement.py` in the daily launcher. Toronto uses the official open-licence solicitation and award datasets. CanadaBuys uses the official new and open notices plus the current fiscal year's awards. Ontario delivery must be stated in the CanadaBuys data. `GTA_RADAR_PUBLIC_PROCUREMENT.csv` contains equipment-related open snapshots and recent awards. `GTA_RADAR_PUBLIC_PROCUREMENT_FIVE_DAY.csv` feeds the internal verification worklist. The five calendar days use the original posting or a publisher-dated amendment where comparison shows changed scope or deadline. Confirm bid status and the original source before publication.
- **Ontario manufacturing programs** are tagged within the existing Ontario Newsroom announcement monitor. The equipment research queue carries the program tag into the verification task. Confirm the named recipient, exact site and scope before treating funding as a purchase signal.
- **OEB and IESO** run through `gta_utility_milestones.py`. Dated OEB facility filings and decisions feed the lifecycle comparison. IESO connection changes retain their undated status and proposed service period separately. The latest results and source errors appear in `GTA_RADAR_UTILITY_MILESTONES.csv` and its status JSON. Source access failures preserve the comparison history.

The standalone runs accept `--results <path-to-GTA_RADAR_RESULTS>`. The additional collectors use public data and make zero model calls. The daily launcher still uses the existing editorial approval process for ComIntel.

## Purpose
Keep every researched public cue visible while prioritizing the few sources most likely to increase *measurable* time-to-discovery or qualified buyer identification.

**North Star:** discover commercial and industrial developments in GTA/Southern Ontario *before relevant vendors are selected*; independently verify a real buyer/operator and public business contact route; sell **10 evidence-backed actionable opportunities** to validate with **2 paying pilot customers**. No subscription search portal. Not just more GIS records.

**Scope discipline:** protect existing V8; US$0.25/day DeepSeek cap; use free official data/deterministic filters; do not add duplicate feeds, false source dates, scraped private numbers, invented procurement status, or unnecessary code upgrades.

**Status vocabulary:** `PILOT_ACTIVE_MANUAL` (exists and user tested); `EXISTING_NOT_YET_IMPROVED` (some collector already exists but enhancement needed); `RESEARCHED_UNBUILT` (public resource studied; new monitoring NOT built); `HYPOTHESIS_VALIDATE` (potential cue; endpoint/reuse/publication timing not confirmed); `LATER_STAGE_VALIDATION` (useful for verification, not earliest discovery).

## Current seven-source early planning baseline (do not mistake it for finished lead-generation)

| Municipal dataset | Location | Status | Distinctive value and caveat |
|---|---|---|---|
| Pre-consultation GIS | Brampton | PILOT_ACTIVE_MANUAL | Often precedes filing; publication date and active procurement still require verification |
| Rezoning / OPA | Brampton | PILOT_ACTIVE_MANUAL | Earlier entitlement interest; multiple phases |
| Site plans | Brampton | PILOT_ACTIVE_MANUAL | Trade-relevant scope; some source `DATE_RECEIVED` absent |
| Site plans | Mississauga | PILOT_ACTIVE_MANUAL | Planned industrial additions |
| Rezonings | Mississauga | PILOT_ACTIVE_MANUAL | Proposed land-use changes |
| Region development GIS | York Region including Vaughan | PILOT_ACTIVE_MANUAL | Some `APPL_GISID` are features, not distinct municipal projects |
| Development GIS | Toronto | PILOT_ACTIVE_MANUAL | Repeated map features grouped by application ID, not proof of unique projects |

**Measured October 24 baseline:** 32,269 official source rows; 94.2% valid application/source dates; 795 commercial review candidates; 165 research-first; just 53 had application dates within 90 days. These numbers are the uploaded CSV snapshot, not newly verified opportunities. A prior Brampton site-plan audit had 1,542 undated features; Toronto and York need identity caution. Candidate seller/buyer verification and whether trades are engaged remain unknown. V8 production has **not** been updated to use this pilot.

## Researched early-cue source catalogue — do not drop any item

### A. Planning **before** normal application or permit (highest early-stage potential)

| Cue | Geography / public lead | Status | Why investigate / what must be proven |
|---|---|---|---|
| Pre-application community meetings | Burlington https://www.burlington.ca/en/planning-and-development/burlington-planning-process.aspx | RESEARCHED_UNBUILT | Proposal surfaced before complete application; collect initial public agenda/post date, developer name, plans |
| Planning & Development Committee and council agenda packages | Brampton public meeting agendas (official portal endpoint to reconfirm) | RESEARCHED_UNBUILT | Project-specific presentations, attachments, proponent names; compare to Brampton GIS date and duplication |
| Council/planning agendas & committee reports | Toronto, Mississauga, Burlington and other GTA councils | RESEARCHED_UNBUILT | Public decision documents, planning studies, early site directions; relevant PDFs not all machine-readable |
| Toronto AIC updates, daily application map updates and ward subscriptions | Toronto https://www.toronto.ca/city-government/planning-development/application-information-centre/ | RESEARCHED_UNBUILT | Test whether alerts/document releases appear **before** existing Toronto GIS collector; don't duplicate |
| Development application notices / subscriptions | Milton https://www.milton.ca/business-development/planning-and-development/development-applications/development-application-notices/ | RESEARCHED_UNBUILT | Potential public notice/post date and project/applicant PDF |
| Current development proposals / subscriber updates | Pickering https://www.pickering.ca/business-building-development/planning-and-development/current-development-proposals/ | RESEARCHED_UNBUILT | Project posting date and supporting documents; don't equate date posted with opportunity open |
| Planning application dashboard | Ajax https://ajax.ca/build-invest/for-developers-builders/planning-development-applications/ | RESEARCHED_UNBUILT | Proposed floor areas, milestones and documents |
| Ward/site-plan and active application pages | Oakville https://www.oakville.ca/business-development/planning-development/active-development-applications/ward-1-development-and-site-plan-applications/ | RESEARCHED_UNBUILT | Applicant and early site plans; requires stable change tracking |
| MappiT | Markham https://www.markham.ca/economic-development-business/planning-development-services/mappit | RESEARCHED_UNBUILT | Municipality-specific planning identities; verify whether earlier than York Region layer |
| PLANit | Vaughan https://www.vaughan.ca/news/explore-enhanced-planit-mapping-tool | RESEARCHED_UNBUILT | Municipality-specific developments; compare against York Region, avoid double counting |
| Development status map | Richmond Hill https://www.richmondhill.ca/en/learn-more/Planning-Development.aspx | RESEARCHED_UNBUILT | Supplement York Region with local stage and site documents |
| Planning / active developments | Hamilton https://www.hamilton.ca/build-invest-grow/planning-development/planning-applications/where-development-happening-hamilton | RESEARCHED_UNBUILT | Southern Ontario expansion after GTA source advantage proven |
| Municipal planning expansion | Halton, Durham, Niagara, Waterloo, other Peel/York municipalities | HYPOTHESIS_VALIDATE | Examine per-municipality original first-publication evidence; expand only when unique value exceeds overlap |
| Zoning/community consultations and minor-variance pages | GTA municipalities | HYPOTHESIS_VALIDATE | May precede permits but predominantly residential or small changes; aggressive relevance filters required |
| Developer presentations and technical attachments | Public council agendas / planning application portals | RESEARCHED_UNBUILT | Identify refrigeration, generation, plant, data centres, loading docks, building areas, tenants, experts; extraction work may be noisy |

### B. Industrial investment and infrastructure intentions (possibly earlier than site plans)

| Cue | Public starting point | Status | Why investigate / what must be proven |
|---|---|---|---|
| Large load and generation connection applications, status changes | IESO https://www.ieso.ca/en/Sector-Participants/Connection-Process/Application-Status | RESEARCHED_UNBUILT | Potential early data-centre, electrical, plant and utility projects; identify locality, named company, queue entry date, already-selected vendors |
| Environmental Registry proposal-stage industrial ECA/EASR | ERO https://ero.ontario.ca/search | EXISTING_NOT_YET_IMPROVED | Radar already has ERO; enhance first-proposal detection and match operators to GIS, avoid duplicate collector |
| Environmental approval decisions / active filings | Ontario Access Environment https://www.ontario.ca/page/list-environmental-approvals-and-registrations | RESEARCHED_UNBUILT | Industrial equipment, water/air/waste permits; many approvals later than planning |
| Environmental Assessment **Notice of Study Commencement**, consultations | Ontario https://www.ontario.ca/page/environmental-assessments and regional/municipal EA notices | RESEARCHED_UNBUILT | Public infrastructure years before construction; distinguish study/proposal from funded tender |
| Public utility capital plans, capacity and infrastructure consultations | Hydro/utility public postings in GTA (provider pages to verify) | HYPOTHESIS_VALIDATE | Possible expansion and load signal; not every planning consultation reveals a customer site |
| Municipal wastewater, water, transit, public works studies | Peel, Toronto, Durham, Halton, Hamilton | RESEARCHED_UNBUILT | Early design/engineering signals and subsequent work-package milestones |
| Economic development investment/relocation announcements | Municipal investment offices, federal/provincial economic development announcements | RESEARCHED_UNBUILT | Company announces plants, major facilities, data centres or relocation prior to permit; news may arrive after vendor decisions |
| Company press releases / industrial tenant expansion plans | Company newsroom and public investor releases | RESEARCHED_UNBUILT | Named organization, spending and capacity; track verified source/public date |
| Industrial/commercial property sales and land acquisitions | Public land/disposition notices and developer releases | HYPOTHESIS_VALIDATE | Possible precursor to development, but many transactions have no construction plans; avoid personal-property data |
| Commercial leasing / pre-leasing / tenant relocation announcements | Public developer/broker/tenant announcements | HYPOTHESIS_VALIDATE | Identify fit-out needs and end tenant; avoid paid/restricted MLS sources and implied buyer claims |
| AGCO public liquor licence applications / data inventory | https://www.agco.ca/en/general/data-inventory | RESEARCHED_UNBUILT | Potential hospitality/restaurant fit-out before opening; test date and false-positive volume |
| Business licensing / occupancy / business registry updates | Municipality-specific public business licences | HYPOTHESIS_VALIDATE | Tenant openings and fit-outs, likely closer to opening than earliest planning |
| Industrial incentives, grants, investment commitments | Provincial/federal economic development announcements | HYPOTHESIS_VALIDATE | Named capital deployments; verify whether factory/office/new build vs headcount only |

### C. Buyer / tender / work-package availability (often later, but actionable)

| Cue | Public starting point | Status | Why investigate / what must be proven |
|---|---|---|---|
| Federal public tenders/new tender files | CanadaBuys https://canadabuys.canada.ca/en | LATER_STAGE_VALIDATION | Clearly procuring entity and response deadlines; useful buyer signal, but not early private industrial procurement |
| Municipal / provincial purchasing RFIs, RFQs, RFPs, pre-qualifications | GTA public procurement pages/portals | LATER_STAGE_VALIDATION | Explicit work scope and deadlines; only if public feed and reuse allowed |
| Tender awards and public contract disclosures | Public-sector buyer award/meeting reports | LATER_STAGE_VALIDATION | Confirm a supplier has already been chosen; avoid offering closed work as an open opportunity |
| General-contractor expressions of interest / trade bid notices | Public developer/general contractor procurement notices | HYPOTHESIS_VALIDATE | May disclose upcoming subcontract awards and trade scopes; don't infer open bids without notice |
| Public planning project developer/owner/agent names | GIS + attached official report | PILOT_ACTIVE_MANUAL | Crucial role disambiguation. Agent/architect `!=` purchasing authority |
| Public business contact route and procurement status | Official business websites, notices, tender contact, company publications | HYPOTHESIS_VALIDATE | Essential for sale-ready lead; verify organization affiliation, lawful public channels and whether vendor selection remains open |

### D. Validation / comparison feeds already in Radar

- Existing building permit feeds in Toronto, Brampton, Mississauga and other locations: **use as LATE comparison**, not default early lead.
- Existing Toronto application feed, York planning, Brampton pre-consultations and staged Mississauga layers: compare every new source against these before adding duplication.
- Existing GTA Radar business discovery, operator/contact attempts and change-based selector: quality and traceable role evidence are the priority; don't process 578k old records just for scale.
- Buyer benchmark products researched in earlier comparisons: Building Radar, GroundIntel, Builtie, BuildMapper, ConstructConnect, Data Axle and Streetwire. Their lessons to test, not claims of equivalent datasets: decision-maker mapping, verified procurement stage, earliest evidence and supplier-specific relevance.

## Why timing isn't proof of an available lead

For **every prospective project**, separately store:
1. `official_document_url` or exact GIS feature
2. `project_or_application_identity` (with grouping confidence)
3. `application_date` (source-supplied, nullable)
4. `official_publication_date` (if published and attributable, otherwise unknown)
5. `radar_first_seen_at` (immutable first observation)
6. `developer_owner_tenant_operator_agent_roles` (each with evidence)
7. `commercial_scope_and_supplier_fit` (evidence, not guessed contract value)
8. `procurement_status` (OPEN / AWARDED / UNKNOWN only when supported)
9. `public_business_contact_route` (not an unverified private number)
10. `cross_source_history`, `reviewer_decision`, `AI_cost`, and `confidence`.

## Source intake gates before adding any feed to daily collection

- Can we lawfully collect it without paid access? What machine-readable endpoint / PDF and update interval exist?
- Do original documents expose a **first public posting date**, not just a submission date?
- Does it reveal a non-residential investment **earlier** than 7 existing planning sources and existing permits?
- How many **new**, unique, substantial, verified potential opportunities per 14-day window?
- Can we identify a real organization and public business contact path without claiming contractors are unselected?
- What operational burden, duplicates, update failure rate, and DeepSeek cost does it impose?
- Do not turn pilot on in unattended V8 or let it spend tokens before it passes these tests.

## Build increment — October 24, 2026 (pilot branch PR #74; NOT V8)

- **Implemented offline-testable watcher:** `early_cue_watch.py` tracks published IESO connection application entries by CAA ID. Marks province-wide location and buyer/procurement status **unverified**. Visible-table pagination/full extraction **not yet live validated**.
- **Implemented limited Burlington source-page watcher:** three identified official development pages, including pre-application references. This does **not** discover all future Burlington proposals yet; an official complete index is the next dependency.
- **Manual Windows launch:** `RUN_EARLY_CUES_PREVIEW.bat`. Outputs new isolated `early_cues_review.sqlite`, source status, research queue, and real post-baseline changes. **No DeepSeek use; no V8 integration.**
- **Brampton eSCRIBE agendas:** official detailed application-item page verified, but automatic current-meeting discovery is still **RESEARCHED_UNBUILT**. ERO proposal enhancements, Toronto AIC and all other catalogued sources are unchanged.
- **Evidence still needed:** successful live execution against publisher pages, pagination/discovery validation, source terms, comparison with the original seven feeds, and any demonstrated unawarded real buyer and 10-lead/two-pilot progress. No historical baseline suddenly becomes new lead.

## Additional build increment — 2026-10-24: Milton / Pickering / ERO proposal pilot

- **Milton:** Official `/news/development-notices/` listing exposes dated public notices with `/news/posts/` project pages. New **manual pilot adapter** `early_public_notices.py` watches the visible first page, captures source-published dates and optionally reads up to 12 newest details. **Not yet live collection verified; later listing pages unimplemented.**
- **Pickering:** Official active development proposal list exposes applicant, address, exact **Date Posted**, project links and supporting descriptions. Same pilot records each published application URL and new changes while respecting roles. **Not yet live collection verified; not a full site plan/permit index.**
- **ERO:** New isolated `ero_proposal_watch` reuses the existing `radar._parse_ero_search_cards` logic to screen bounded recent search pages for industrial/environmental notices *explicitly at Proposal stage*, preserving proposal dates. **Not a change to V8's enabled ERO source, not a guarantee of GTA location or full feed coverage.**
- **Manual combined runner:** `RUN_EARLY_CUES_PREVIEW.bat` now launches the existing IESO/Burlington watcher plus the new Milton/Pickering/ERO watcher. It does **not** rerun the seven GIS baselines. New independent `early_public_notices_review.sqlite` database; no DeepSeek.
- **Not solved by code yet:** Brampton eSCRIBE calendar/agenda discovery can return 403 to non-browser clients; do not bypass restrictions or label it automated. Burlington citywide preapplication discovery, exact first-posting-date comparison, verified operator/buyer and tender availability, early source rights and two paying pilots remain unmet.
- Review the pilot limits and test checklist in `EARLY_PUBLIC_NOTICES_PILOT.md`. This entry updates status without removing any earlier researched categories.

## Further October 24 build on isolated draft branch (still not live validated)

**Phase 2A — Burlington and Brampton pre-application/committee discovery:**
- `early_discovery_watch.py` follows the official Burlington planning navigation to ward project lists and individual project pages, with bounded fetches and fail-closed behavior if municipal HTML becomes inaccessible.
- Brampton Planning & Development Committee eSCRIBE published meeting calendar is now linked from the official public site; extracts agenda application numbers, purpose, party descriptions and meeting dates from publicly accessible pages. Agenda publication dates are still unverified. 403/JS failures will be reported rather than worked around.
- **Source status:** adapters implemented / offline tests passed, **live publisher coverage NOT verified**.

**Phase 2B — new business-investment and direct buying-signal lanes:**
- `early_investment_tenders.py`: official Ontario all-news RSS news releases, screened for proposed manufacturing/facility investment, and the federal-only CanadaBuys open tender CSV. Open government tenders are source-snapshot open notices with deadlines to verify—not private unawarded GTA contracts.
- `toronto_aic_email_import.py`: voluntary, offline importer of official Toronto AIC e-update email files, WITHOUT accessing email or subscribing the user. Header dates are not official posting dates; requires original city application verification.
- **Source status:** implemented / offline tests added, **live RSS/CSV access and any subscriber input NOT verified**.

**Phase 2C — cross-source proof rather than record proliferation:**
- `early_evidence_match.py` loads only isolated pilot SQLite history, proposes **same-city and exact-numbered street** evidence pairs for human review, and distinguishes publisher posting date from receipt date vs Radar's first-seen date. Matches do not establish one project, contractor availability, or true permit lead-time advantage.
- `early_pilot_summary.py` writes `EARLY_PILOT_RUN_SUMMARY.txt` and `EARLY_TOP_RESEARCH_PREVIEW.csv` as RESEARCH-ONLY outputs.
- One manual `RUN_EARLY_CUES_PREVIEW.bat` runs the new collectors and analysis without recollecting 32k original GIS rows or altering V8 / the US$0.25/day DeepSeek budget.
- **Current source status remains NOT LIVE TESTED.** User is away from their PC; do not turn adapters into scheduled production feeds merely because CI passes.

**Deferred researched sources are NOT forgotten:** individual planning portal adapters for Ajax, Oakville, Markham, Vaughan, Richmond Hill, Hamilton, Niagara and Waterloo; municipal/provincial tenders and award feeds, prequalified GC bid invitations, Access Environment, environmental assessments, AGCO opening clues, utility capital planning beyond IESO, property leasing/acquisitions and company tenant moves. Their official endpoint schemas and incremental edge require evidence before building specific live collectors.

### Ajax official planning index — new review-only pilot, October 24, 2026

- `early_ajax_watch.py` reads the official Ajax public planning property/application index (https://ajaxmaps.ajax.ca/bootrest/planningapps/property.html), capturing indexed civic addresses, planning file IDs and publicly displayed application status.
- This is **code implemented / offline test PASSED / live Ajax website NOT YET VALIDATED**. It does **not** infer project use, buyer identity, submission/publication dates or open procurement from the index.
- History stored separately in `data/early_ajax_review.sqlite`; first-run entries are baselines rather than "NEW" opportunities, and incomplete/blocked indexes fail closed.
- `RUN_EARLY_CUES_PREVIEW.bat` now invokes Ajax along with the earlier collectors, evidence matcher and combined health report. CI run `40116559904` passed Windows/Linux on the Ajax implementation snapshot.
- Other researched municipal sources remain in the register, not discarded merely because Ajax now has a first adapter.

## October 24 later expansion: Oakville, real live checks and business evidence gates

**New implementation, draft PR #74 only:**
- `early_oakville_watch.py`: discovers seven official Oakville development/site-plan ward lists and records application-level history, with bounded separate project descriptions and labeled supporting-document months. Official project pages often show company, street, scope, and multiple submissions. **Document month is NOT an attributable first-public-posted date.** Planning office email is not the purchasing contact.
- `early_buyer_evidence.py`: preserves annotated buyer/operator and open-procurement evidence in reviewer worksheets; requires original citations and current proof before formal case completeness. **The code never claims an auto-verified sales-ready lead.**
- `early_leadtime_evidence.py`: requires human confirmation of SAME project plus public notice evidence before measuring source lead-time, instead of calculating a spurious date advantage from application receipt dates.
- `early_live_source_probe.py`: bounded public source read-only smoke checks from GitHub Actions, no DeepSeek, login, private contact acquisition or V8 changes.

**Observed source-health on October 24 (GitHub one-shot run `40117942636`):**
- Oakville seven official ward links PASSED; Milton initial news listings parsed 10; Pickering current-applications table parsed 27; Brampton published calendar parsed 1 planning-meeting link. These are not proven live projects/lead counts, and each source still requires full collection and rights review.
- IESO status HTML project table NOT present in GitHub response; source may be browser-rendered. Burlington planning ward index returned HTTP 403 on GitHub; no bypass. Ajax applications index response did not expose expected markup. **Those adapters must remain pilot-only and must not be called operational until their access is resolved legally.**
- Ontario investment RSS and CanadaBuys CSV were not included in the same one-shot seven-source probe; existing code tests only synthetic fixtures.

**Still researched, not built as verified usable collectors:** Markham MappiT and Vaughan PLANit GIS dashboard, Richmond Hill planning/status GIS, Hamilton interactive planning map, later Niagara/Waterloo geographies, land sales/commercial leasing, AGCO-specific fit-out inference, Ontario environmental assessment commencements, municipal public procurement/awards and supplier/vendor contact validation. AGCO and ERO already have collectors in the legacy V8 source config; do not duplicate merely to increase collection totals.

The short-term priority remains measuring whether existing new early sources expose an actual official public notice **before** later site plan/permit milestones, plus independently verifying the first 10 paying-customer-worthy leads. Do not add more unstable map scrapers until sources pass publisher access, documentation rights and demonstrated incremental information gates.

## Hamilton official early planning feeds: live check passed October 24, 2026

- **Hamilton GIS Development Applications (FeatureServer layer 2):** Source publishes `OBJECTID`, `FILE_NUM`, `FILE_TYPE`, `ADDRESS`, `FILE_YEAR`, `DESCRIP`, including some **Formal Consultation** filings. Implemented bounded complete ID-based ArcGIS collector `early_hamilton_watch.py`. Live GitHub one-shot run `40119237492` retrieved **5,237 features** with 0 baseline NEW alerts. GIS features are not necessarily unique projects. `FILE_YEAR` is **not** exact submission or publication date; publisher supplies no current status, buyer, or bidding information in those fields.
- **Hamilton Planning Act public notices:** Official City published individual Complete Application / Public Meeting notices contain explicit **Published** dates, descriptions, project addresses, proponent claims and file numbers. New source collector in `early_hamilton_watch.py` monitors a **bounded first notice listing page** and fetches up to 20 article details; those without individual file numbers are excluded from project queue. The one-shot live test parsed **5 file-specific dated notices from the first 8 articles**, with 0 first-run fake new alerts.
- **Original sources:** https://www.hamilton.ca/build-invest-grow/planning-development/planning-applications/where-development-happening-hamilton and https://www.hamilton.ca/city-council/news-notices/news-releases?category=143&sort_bef_combine=date_DESC&tags=594
- **Reuse:** City of Hamilton's open data licence allows lawful commercial reuse with mandatory attribution (`Contains public sector Data made available under the City of Hamilton’s Open Data Licence`), subject to its Acceptable Use Agreement, privacy and third-party limits. The open data licence does not automatically grant redistribution rights for every news article/photo attachment.
- **Example early commercial candidates:** 844 Glancaster Road Ancaster industrial subdivision (May 11, 2026 notice; Alba Developments, DPA-2026-00043), 1310 South Service Road Stoney Creek (September 18, 2026 notice; Forum Properties, commercial parking expansion plus residential works). Neither is a verified open vendor contract.
- **Isolation:** own `data/early_hamilton_review.sqlite`; records in the read-only cross-source matcher and combined Windows `RUN_EARLY_CUES_PREVIEW.bat`. **Not merged into V8 and DeepSeek untouched.**
- **Source priority:** Hamilton now has a technically verified live API plus notice-publication dates. Still prove actual incremental disclosure advantage, company/purchasing roles, relevant work availability and supplier willingness to pay. See draft `HAMILTON_EARLY_PILOT.md`.

## Hamilton qualification work completed October 24, 2026 — don't conflate sourced companies with open contracts

- **Live City data second check** (GitHub one-shot `40120709033`): 5,237 original GIS features + five individually dated public notices; first run baseline 0 false NEW records.
- **New `hamilton_industrial_triage.py`** screens 2024–2026 GIS planning descriptions for industrial/technical needs and formal consultations. Initial result **257 potentially relevant GIS feature files, NOT 257 verified separate projects**; top 200 exported for manual review. Only matching exact municipal file numbers provides a stronger notice join. Same address is REVIEW only; `FILE_YEAR` is not first public posting date.
- **Operator / business identity cross-checks:** `FC-2026-00161` (1119 Barton St, approx 1,196 m² cured meat plant addition) has independent Ontario ERO and company website evidence that **Venetian Meats operates at the address** (does not prove it is applicant). `FC-2026-00239` (1133 Industrial Drive industrial/ship-loading redevelopment) connects to HCT Group's published Terminal 2 location; HOPA Ports also lists this property, so **operator vs property owner/applicant must be distinguished**. `FCSP-26-009` (1431 Wilson St, approx 7,689m² industrial warehouse) still has no verified developer; an older industrial land listing isn't purchasing proof.
- **Late-stage veto:** `FCSP-25-066` (420 Garner Rd W) has official Enbridge owner / Stantec agent evidence in City council materials and Ward 12 project website calls it **UNDER CONSTRUCTION**. A normal early-planning score would be misleading, so the triage now downgrades it to `REVIEW_LATE_STAGE` using `research/hamilton_formal_consultation_followups_20261024.json`.
- **Strongest company/developer evidence:** City notice + developer website confirm Alba's proposed 844 Glancaster Road industrial subdivision, about 1 million sq ft and 2028 target; `info@alba.ca` is a **general company channel**, not procurement. Federal August 31, 2026 publication documents **nine funded Hamilton manufacturing upgrades** and public operator business channels, but equipment may already be contracted; Whitebird/Moyy already uses some installed corrugation technology, so don't infer new machine purchase opportunity. Slate's Steelport is a long-horizon project and its own Q&A confirms no data centre tenant/opening date; no invented open data-centre trade.
- **Persisted files on draft pilot PR #74:** `HAMILTON_QUALIFICATION_FINDINGS_20261024.md`, `research/hamilton_public_business_evidence_20261024.json` (12 cases), `research/hamilton_formal_consultation_followups_20261024.json` (7 file follow-ups), `hamilton_company_evidence_export.py` and `hamilton_industrial_triage.py`. Their outputs are in the one-click manual `RUN_EARLY_CUES_PREVIEW.bat`. **New complete CI GREEN on run `40121152069` for the critical stage veto; all separate from V8, no DeepSeek spend or outreach.**
- **Business scoreboard remains 0 independently verified unawarded private contracts / 0 verified named purchasing officers; 10 sale-ready opportunities and 2 paid pilots NOT achieved.** Public sales inbox is not a buyer; documentation never claims otherwise.
- **Next evidence gates:** first, independently establish original consultation applicant/owner and current stage for Venetian 1119 and HCT 1133; second, determine developer procurement and bid window for Alba 844; third, identify unawarded machinery packages for the nine government-funded manufacturers. Contact-only findings are not sellable yet.

## Oct 24 additional close-the-gap work — verified source quality and commercial readiness

**Important scope correction, 1133 Industrial Drive Hamilton**: Ontario ERO #019-8711 (waste facility permit for 2388455 Ontario Inc. / XCAVAC Ontario) was **originally proposed May 21, 2024** and **withdrawn August 13, 2026** (https://ero.ontario.ca/notice/019-8711). The City May 2026 building permit audit also shows **permit 26-101057 for demolition of a 404 m² Building G** at the same street address (https://www.hamilton.ca/sites/default/files/2026-06/building-activity-may2026-statscan.pdf, page 9). Neither is automatically the same scope as 2026 formal consultation **FC-2026-00239** (industrial redevelopment), HCT terminal operations or HOPA's property leasing. **Do not transfer one project's withdrawal or builder to another project merely because they share an address.** The separate exact-scope classification is now enforced by `early_project_scope_audit.py` and research input `research/hamilton_scope_stage_evidence_20261024.json`. City Hamilton and HOPA have legitimate public bid portals, but no project-specific open construction package has been verified from them.

**Early disclosure discipline:** `early_evidence_match.py` no longer computes numerical lead-time from same-address different-company records, even when both have dates. Explicit municipal file IDs are retained for possible exact-application review; `early_leadtime_evidence.py` separately requires human-confirmed identical project identity and actual original public posting evidence. **Zero validated earliest-date advantage** established so far. Existing York identity grouping and Brampton missing receipt dates still need reconciliation.

**New official Markham signal:** https://www.markham.ca/economic-development-business/planning-development-services/current-planning-applications-and-agendas publicly maintains biweekly application circulation PDFs, with file ID, applicant, circulation date, ward and site. New **`early_markham_circulation.py`** isolates first-seen history of newly linked reports; one-shot live test successfully baselined **63** official PDF links (not 63 new applications). The official Sep 28–Oct 11 2026 report includes 3 nonresidential candidates: `SPC 26-137507` (4412 14th Ave parking expansion; Neamsby Investments), `SPC 26-134020` (5500 19th Ave industrial; Orca Communities) and `SPC 26-135992` (5000 Highway 7 East commercial; Cadillac Fairview). The report's summary banner says '2 applications' but the table itself lists **5**; trust item-level evidence. **Circulation dates are not first public posted dates**; all are buyer/procurement unverified. Original PDF: https://www.markham.ca/sites/default/files/2026-10/Circulated%20Planning%20Development%20Applications%20September%2028%20to%20October%2011_AOD.pdf. Item evidence file: `research/markham_2026_10_circulation_review.json`. Individual PDF item extraction is still a manual source research step; new reports are monitored.

**Product sample without premature marketing:** `early_product_evidence_preview.py` generates `GTA_RADAR_INTERNAL_EVIDENCE_DOSSIERS.html` and `GTA_RADAR_INTERNAL_QUALIFICATION_SCORECARD.json` from **22** pre-researched Hamilton/Markham cases. Neither marks an opportunity buyer-verified nor confirms open procurement; external distribution is explicitly blocked. Buyers and vendor selection are still the decisive missing work, NOT more unverified feeds. Full matrix of all seven priorities and remaining steps: `GTA_RADAR_SEVEN_PRIORITY_CLOSURE_20261024.md` in draft PR #74.

**Tests:** Full Windows + Ubuntu GitHub Actions unit suites passed on the 2026-10-24 isolated code snapshot. Markham live index run passed. No V8, scheduler, outreach or DeepSeek budget changes. Do not merge before permission/rate-limit/live-quality gates.

## Actual Windows pilot ZIP audited October 24 — fixes after user's desktop test

**Pilot run successful overall, but 4 source adapters failed:** all original 7 GIS feeds succeeded (32,269 features); Hamilton full 5,237 GIS + 14 dated notices succeeded; Oakville 7 wards/146 applications/6 details succeeded; Markham 63 biweekly PDF links succeeded; Pickering 27, Milton 10, ERO proposals 20, Ontario government RSS 15 and CanadaBuys current open 891 succeeded. **IESO HTML table absent**, **Burlington citywide discovery failed due to one inaccessible 4103 Palladium Way detail page** (three independent known Burlington pages succeeded), **Brampton planning agenda content mismatch**, **Ajax application index heading absent**. Toronto AIC email importer NO_EMAIL_INPUT was optional, not a defect.

**Material data-quality correction:** old `EARLY_TOP_RESEARCH_PREVIEW.csv` selected 50 Brampton preconsultation items, some from 2019, over more recent publicly dated records because no project-age check. Fix committed to `early_pilot_summary.py`: require first published notice in past 180 days, or recent application *receipt date*, correctly labeled NOT public publication; exclude unlocated Ontario-wide and federal tenders from local private-work ranking. Applying to the actual uploaded desktop results yields **179 freshness-eligible research records**; diversified top 50 = Brampton 18, Toronto 18, Hamilton 7, Mississauga 4, Milton 2, Pickering 1. `early_buyer_evidence.py` now creates a fresh top-100 manageable human worklist, retaining previously annotated cases, rather than 9,428 baseline historical rows with no human review.

**Still not verified:** real private purchasing contacts, work packages or vendor selection, actual positive same-project public leadtime, 10 commercial sale-ready opportunities, 2 paying buyers. The initial 2,381 same-address matches are not verified identical projects. Brampton 1,542 site-plan records and York 319 features with missing/invalid date remain separate quality backlog.

**Repo evidence:** isolated draft PR #74 `DESKTOP_PILOT_TEST_REVIEW_20261024.md`; regression `tests/test_early_freshness_ranking.py` passed on Windows and Linux, GitHub run `40131733699` (newest package run `40131881431` passed both). Production V8, scheduled run, current DeepSeek daily budget and outreach untouched.

## Four original failed collectors — actual publisher repairs and limitations (2026-10-24)

The user's real Windows ZIP exposed failures in **IESO, Ajax, Brampton PDC and Burlington citywide**. On isolated draft PR #74:

- **IESO: FIXED and live SUCCESS**. The official publisher's application-status page uses a JavaScript W2UI grid backed by publicly readable official `applicationstatusdata.json` (2,085 source entries at test). `early_cue_watch.py` now consumes that JSON directly. The CAA ID's year is NOT a first public posting date, and applicant is not a purchasing decision maker.
- **Ajax: FIXED and live SUCCESS**. Old `bootrest/planningapps/property.html` layout no longer exposes records. New `early_ajax_arcgis.py` uses official public `Planning/Apps_Dev/MapServer` layers **0 pre-consultation, 1 active** (live 10 + 88 = 98 public GIS features), complete ObjectID batching, applicant, type, nonres floor area and submitted date (not first public posted). Layer 3 is duplicate active visualization and is omitted to avoid double count.
- **Brampton Planning & Development Committee: PARTIAL**. Publisher's eSCRIBE meeting calendar works (live one committee meeting in tested window), but `Meeting.aspx` returns JavaScript shell with no original agenda details via ordinary GET. The collector now saves calendar-only **noncommercial non-buyer** rows, labeled `PARTIAL_CALENDAR_ONLY`; NO actual OZS/SPA file items claimed. Actual agenda item access remains unresolved.
- **Burlington: PUBLISHER BLOCKED / PARTIAL**. Publisher sends HTTP 403 for home index on GitHub runners and one project detail page on desktop. When some ward/project pages are readable, collector emits a partial review and denied-URL audit while refusing to commit incomplete full coverage/new alerts. Do not bypass protection or call source complete. Existing 3 known project seed pages are a separate nonexhaustive watcher.
- **Verification:** full Windows/Linux unit regression passed on code snapshot; one-shot live Action `40133850905` verifies IESO and Ajax, Brampton PARTIAL and Burlington 403. Manual Windows rerun packaged as `RETEST_FOUR_EARLY_SOURCES.bat`, no V8, no DeepSeek or scheduler. Complete detail `EARLY_COLLECTOR_REPAIR_REPORT_20261024.md` on feature branch.
- Still need: confirm Burlington publisher-authorized alternate feed, real Brampton individual agenda item dataset, opportunity buyer/vendor qualification, measured first-public-to-later-stage time advantage. 2 fixed feeds alone do not make saleable opportunities.

## Priority windows without losing lower-priority sources

**Now:** source-age advantage comparison for Burlington preapplication/Brampton agendas, IESO connection queue, and existing ERO enhancement; alongside verification of the strongest 10–15 recent industrial opportunities.

**Then:** Toronto AIC and Milton/Pickering/Ajax original posting dates; check whether they beat already collected GIS sources.

**Later / conditional:** Oakville, Markham, Vaughan, Richmond Hill, Hamilton, additional Southern Ontario, AGCO, leasing/land, investment announcements, environmental assessments, tenders and procurement availability.

**Every biweekly review:** scan *all* catalogue rows for newly actionable/overdue items; spotlight 3 best actions but also mention deferred areas and their reason. Don't silently erase or replace older research when adding new findings. Mark each item `not tested / tested-no edge / pilot / production` and record the evidence when status changes.

## Success measures
- `verified_actionable_opportunities`: target **10**, require work scope, current project stage, responsible buyer, public channel, and unawarded-work evidence or clearly bounded uncertainty.
- `paying_pilot_customers`: target **2**.
- `documented_early_advantage_days` on same identified projects and sources.
- `qualified_new_projects_per_week` and `provider_feedback`.
- `AI_spend_usd_per_day`: at or below **$0.25**.

**Do not confuse sourced possibility, implementation, and verified lead. The research register is complete as a catalogue, not a guarantee that every public page has a tested feed.**


### December 1, 2026 — Niagara regional alternative research

Fort Erie and Port Colborne remain unresolved for municipal application collection. Niagara Open Data's [capital budget catalogue](https://niagaraopendata.ca/dataset/niagara-region-capital-budget) was located, but direct access returned HTTP 403; do not retry through bypasses. The [Fort Erie publisher catalogue](https://niagaraopendata.ca/organization/town-of-fort-erie) also returned HTTP 403. Niagara Falls and Welland datasets are municipality-specific and must not be presented as coverage of Fort Erie or Port Colborne.

The Region's [current website terms](https://www.niagararegion.ca/government-and-council/accountability-and-transparency/disclaimers-and-terms-of-use/) restrict commercial use of website content absent consent. Keep the following URL pointers for permission requests or independent verification through licensed sources; do not ingest the underlying pages into the commercial platform or publish them based on this review:

- Fort Erie: [wastewater servicing strategy](https://www.niagararegion.ca/projects-and-priorities/construction-projects/fort-erie-long-term-wastewater-servicing-strategy/), [Lakeshore pumping station](https://www.niagararegion.ca/projects-and-priorities/construction-projects/lakeshore-road-sewage-pumping-station/).
- Port Colborne: [Fares Street pumping station](https://www.niagararegion.ca/projects-and-priorities/construction-projects/fares-street-sewage-pumping-station/), [Arena pumping station](https://www.niagararegion.ca/projects-and-priorities/construction-projects/arena-sewage-pumping-station/), [Eastside employment lands servicing](https://www.niagararegion.ca/projects-and-priorities/construction-projects/eastside-employment-lands-water-and-wastewater-servicing/).

Prioritize the already implemented, licensed Ontario Builds reference lane for these municipalities. The daily coverage report now exposes its per-city current and retained reference counts separately from live municipal collection, without increasing requests or claiming new leads. Next acceptance: a successful licensed download with actual municipality counts and independent procurement-stage checks; request a permitted regional capital-project export separately. No source permissions, fresh publication dates or municipal activation established.
