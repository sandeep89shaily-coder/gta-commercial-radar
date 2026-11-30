# Alberta pilot source register — 2026-11-30

Internal pilot only. Ontario production and public feed are unchanged. No paid AI calls. Source dates are not necessarily first-publication dates.

| Source | Official evidence | Status |
|---|---|---|
| Calgary development permits | https://data.calgary.ca/Business-and-Economic-Activity/Development-Permits/6933-unw5 | Adapter written; API response not yet verified |
| Calgary building permits | https://data.calgary.ca/Business-and-Economic-Activity/Building-Permits/c2es-76ed | Adapter written; API response not yet verified |
| Edmonton development permits | https://data.edmonton.ca/Urban-Planning-Economy/Development-Permits-from-2019-to-present/q4gd-6q9r | Adapter written; approval dates only; live response not verified |
| Edmonton general building permits | https://data.edmonton.ca/w/24uj-dj8v/depj-dfck | Adapter written; live schema incl. address and issue date not verified |
| Red Deer building permits | https://data.reddeer.ca/buildingpermits | Adapter written; official metadata accessible; CSV link identified but bytes and date format not verified |
| Lethbridge building and subtrade permits | https://www.lethbridge.ca/building-and-renovating/monthly-building-statistics/ | Research pending exact machine-readable endpoint and rights |
| Edmonton daily development applications | https://www.edmonton.ca/business_economy/licences_permits/development-applications-list | Research pending access and date basis |
| Alberta major projects | https://majorprojects.alberta.ca/ and https://open.canada.ca/data/en/dataset/3e4efd44-7a00-46d1-9c7c-171028a01066 | Research pending export schema, recency and rights; province-wide $5M+ inventory; catalogue metadata June 17 2026 is not a project date |
| Industrial Heartland | https://www.alberta.ca/industrial-heartland-designated-industrial-zone | Prioritize Fort Saskatchewan, Lamont, Strathcona and Sturgeon counties and Edmonton. Boundary layer is geography, not a project feed: https://geospatial.alberta.ca/titan/rest/services/boundaries/resource_designated_industrial_zone/FeatureServer/0 |

Red Deer terms explicitly allow commercial use with attribution, excluding personal information and third-party rights: https://data.reddeer.ca/about. The CSV parser discards contractor fields and holds ambiguous date formats. It does not imply publication clearance for any row. Calgary and Edmonton terms need final review before any public release.

Initial repository test run 46519717633: syntax succeeded; inspected Ubuntu job ran 1464 tests, 4 failures, 1 error, 1 skipped. Reported failures concerned existing website contact/asset/map validation and launcher mock, not Alberta tests. Red Deer added afterwards; recheck its own tests and all CI results. Do not disable existing safeguards to pass CI.

Acceptance: verify robots, terms, API responses, field mapping, date basis, pagination, duplicates, source counts, dated sample records, independent evidence, and Windows output before promotion. Run locally with python gta_alberta_municipal_pilot.py --output ALBERTA_PILOT (requests and tzdata required). No automatic publication. 


## Follow-up — official resources and CSV diagnostic

- Lethbridge development: https://gis.lethbridge.ca/OpenData/DataSets/DevelopmentPermits.csv (daily outcome data; not necessarily applications still pending). Catalogue ID f725a98ee2e8403b9572d6e5b8453e7a.
- Lethbridge building: https://gis.lethbridge.ca/OpenData/DataSets/BuildingPermits.csv (daily building permits and applications, excludes trade permits). Catalogue ID 1c9fc1bb0b9a4f9ca2d631c1a7ed6a67. City's open data licence requires review.
- Major projects: https://open.alberta.ca/dataset/3e4efd44-7a00-46d1-9c7c-171028a01066/resource/b69a4239-06fb-4e02-b011-7de59ced8fa3/download/majorprojects.csv (official catalogue lists CSV under Alberta open licence; inspect actual schema, currency, stage and project identifiers). Methodology https://majorprojects.alberta.ca/methodology. Do not convert inventory additions/changes into dated procurement leads.
- Energy regulator application notices: https://webapps.aer.ca/pnoa ; decisions https://webapps.aer.ca/pod ; https://www.aer.ca/applications-and-notices/application-status-and-notices . Searchable application number, company, date and scope. Research exact allowed reuse, public export and date semantics before automated collection. No automated adapter yet.
- Provincial environmental assessments: https://www.alberta.ca/environmental-impact-assessments-current-projects . Research permitted collection of specific dated project documents. No automated adapter yet.
- Industrial Heartland EPEA application pathway: https://www.aer.ca/applications-and-notices/application-processes/environmental-protection-and-enhancement-act-and-water-act-application-projects . This is a regulatory source, not an open bid register.

CSV bytes inaccessible through browser retrieval; no field mappings invented. New `gta_alberta_csv_diagnostic.py` checks robots, bounded official downloads, CSV shape, row counts, header names and field population without exporting record values. Use only after confirming applicable licence/terms. `RUN_ALBERTA_PILOT.bat` runs five existing permit adapters and three diagnostic probes separately, default output Desktop/ALBERTA_PILOT_RESULTS. Do not count diagnostic probes as operational collectors.

CI run 46522117462: inspected Ubuntu 3.11 job ran 1465 tests, four failures, one error, one skipped; same website and launcher failures as previous run, no reported Alberta failures. Two diagnostic tests added subsequently, pending CI. Live validation remains outstanding. Ontario unchanged.


## Calgary land-use and live validation

Official source https://data.calgary.ca/Business-and-Economic-Activity/Land-Use-Redesignation-Applications/33vi-ew4s ; city metadata confirms permitnum, applieddate, description, address, statuscurrent, permittype and proposedlud. New adapter recognizes industrial zoning signals as well as commercial descriptions; not an established project or open contract. Source date is land-use application date. Open Calgary terms https://data.calgary.ca/stories/s/Open-Calgary-Terms-of-Use/u45n-7awa permit commercial reuse with attribution and exclusions. Red Deer metadata and advertised columns verified, CSV bytes still unverified. Edmonton open data terms apply; redistribution remains held pending compliance.

CI run 46522761716: inspected Linux job 1467 tests, 4 failures, 1 error, 1 skipped, unchanged unrelated tests. New land-use test added thereafter. Added branch-scoped Alberta pilot validation workflow with targeted tests, separate official-host live Calgary/Edmonton/Red Deer runs, read-only repository permissions, no API keys, no artifacts or project records uploaded, temporary output removed. Results pending; live source status must be checked. The workflow is not a production schedule. Ontario remains untouched.


## First live baseline — November 30, 2026

GitHub Actions run 46524005109 (https://github.com/sandeep89shaily-coder/gta-commercial-radar/actions/runs/46524005109): all nine targeted Alberta regression tests passed. Calgary development 1,353 raw / 175 commercial / 4 five-day; Calgary land-use 76 / 6 / 1; Calgary building 5,749 / 581 / 3; Edmonton development 1,374 / 112 / 2. Total 8,552 source records, 874 commercial candidate records, 10 five-day candidates. These are not deduplicated cross-source projects, verified buyers or open procurement. Baseline only; no proof of first public disclosure. Counts-only cloud validation deleted temporary records.

Edmonton building timed out; Red Deer returned HTTP 302 (stage initially unknown). Added one bounded retry for transient network failures, smaller Edmonton pages, same-origin HTTPS redirects only for the Red Deer CSV (robots checked at target), explicit Red Deer failure stage, and three regression tests. The new validation workflow also probes Lethbridge and Alberta major-project CSV schemas without exporting records. Retest pending. Red Deer published metadata and JSON entrypoint confirm official dataset: https://data.reddeer.ca/api/datasets/building-permits/metadata and https://data.reddeer.ca/api/datasets/building-permits?skip=0&take=50 . Do not assume JSON paging or filter syntax works until tested; do not bypass denied or uncertain access. Ontario production and public feed unchanged.


## Second live validation — run 46526054701

All 12 targeted tests passed. Calgary unchanged (1,353/175/4 development, 76/6/1 land-use, 5,749/581/3 building; raw/commercial/five-day). Edmonton development 1,374/112/2 and building 3,781/603/25 now both work. Total 12,333 raw, 1,477 commercial candidate records, 35 five-day candidates. No cross-source project deduplication or buyer verification. Red Deer download now succeeds but CSV schema differs; added restricted header diagnostics to identify mismatch.

Three CSV diagnostic downloads succeeded: Lethbridge development 37,704 historical rows, building 35,783 historical rows, major projects 835 inventory rows. Lethbridge FOLDERNUMBER, APPLICATIONDATE, ADDRESS, FOLDERSTATUS, FOLDERTYPE, REPORTCODE observed; building also STATSCANADABUILDINGCODEDESC, STATSCANADAWORKCODEDESC and CONSTRUCTIONVALUE. Development lacks a detailed description; classification-only signal, no inferred scope. Mapped both with strict ISO date and identity gates; live mapping and licence text verification pending. Major inventory fields confirmed including ID, Name, Sector, Stage, Cost, Developer, Construction Contractor, Recently Added, Website and Schedule. Added separate lifecycle tracker retaining raw estimated cost and schedule, developer/contractor hints; no verified first-publication dates; five-day queue intentionally empty. Publisher methodology https://majorprojects.alberta.ca/methodology and licence https://open.alberta.ca/licence. Published monthly update https://economicdashboard.alberta.ca/articles-pages/major-projects-feeds/october-2026-major-projects-updates/ (Nov 2, not five-day). New code, tests, workflow and launcher committed; mapped live validation pending. Ontario unchanged.


## Successful live validation — November 30, 2026

Run 46527844289: all nine collectors and 19 targeted tests passed. Calgary development 1,353/175/4; land use 76/6/1; building 5,749/581/3. Edmonton development 1,374/112/2; building 3,781/602/25. Red Deer building 247/52/3. Lethbridge development 284/0/0; building 364/35/0. Total 13,228 dated municipal records, 1,563 commercial candidate records, 38 five-day candidates (raw/commercial/five-day). Lethbridge development zero commercial matches reflects classification limitations, not proven absence of development. Major inventory 835 records, 703 non-residential active candidates (510 announced, 193 under construction), zero dated five-day candidates. No cross-source unique-project or buyer-ready claim. Source records deleted from cloud runner, counts retained in logs. Ontario unchanged; general Radar CI still failing existing tests.

Added gta_alberta_research_queue.py and two tests after the successful run. Separate dated municipal review and undated top-50 major-project priority CSVs; stage/sector/keyword scoring is a research heuristic, not opportunity verification. Windows pilot launcher now runs this stage. New queue tests and Windows run pending. Do not automatically publish any output or use paid AI. Customer research requires individually verified site, original source evidence and dates, business contacts, procurement and vendor appointment status. Before external distribution finalize source reuse conditions (especially Edmonton and Lethbridge).

Desktop pilot: extract branch ZIP https://github.com/sandeep89shaily-coder/gta-commercial-radar/archive/refs/heads/feature/alberta-municipal-pilot-20261130.zip to a separate folder, run RUN_ALBERTA_PILOT.bat with existing Python requests/tzdata environment. Default output Desktop/ALBERTA_PILOT_RESULTS. Ontario launchers/database untouched. Do not confuse old status files with current runs; inspect all exit codes.


## Expansion source discovery and queue safety — Nov 30

- Wood Buffalo (Fort McMurray): https://www.rmwb.ca/business-development-and-building/permit-data-and-analytics/ officially links raw safety codes data at https://www.rmwb.ca/media/prrji0po/safety-codes-data.xlsx . Dashboard updated first of each month; spreadsheet download link confirmed but bytes/schema not inspected, licence and commercial reuse not verified. Do not count as live collector. Weekly development notice example https://www.rmwb.ca/news/posts/development-permits-nov-26-2026/ has page publication Nov 25, notice date Nov 26 and appeal deadline Dec 17, with exact IDs. These are three separate date types. Example non-residential project 2026-DP-00119 Westwood school replacement; no supplier availability established. Official notices and spreadsheet are separate sources with different timing. Request reuse/automated access terms before building extraction.
- Grande Prairie official economic development links https://cityofgp.com/economic-development/investor-resources/economic-profile-data to https://opendata-cityofgp.hub.arcgis.com/search?q=inspection (dynamic portal, exact dataset ID still unresolved); monthly report index https://cityofgp.com/business-development/reports-studies-plans . No operational adapter.
- Fort Saskatchewan official permit reports https://www.fortsask.ca/business-development/development-construction/approved-building-and-development-permits/; weekly and monthly report formats differ, rights review pending.
- Strathcona official open data policy https://www.strathcona.ca/council-county/facts-stats-and-forecasts/open-data/ identifies Open Government License - Strathcona and opendata@strathcona.ca; exact permit item and licence terms require confirmation. Do not assume unrelated ArcGIS services are county-owned.
- Sturgeon notice source https://www.sturgeoncounty.ca/building-development/development-notices/; reuse pending.
- Research queue now requires a same Alberta-local calendar day observed timestamp, rejects duplicate source groups, reports partial sources and can combine geographically split live snapshots. Added a timezone regression test and counts-only CI stage for the combined queue. Freshness check does not certify source publication date. Retest pending. No municipal source count increased by this research, no paid API calls, no production publication.
