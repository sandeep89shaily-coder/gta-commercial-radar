# Company change intelligence pilot

Closes no issues until acceptance; related #562 and #563. Both collectors are one stage of the full desktop runner; no new scheduler. Results are review-only, not public project records. Ontario only, no Alberta, no paid AI.

Create COMPANY_CHANGE_SOURCES.json in the existing GTA_RADAR_RESULTS directory (not in the tracked code checkout). Example schema (fictional URL, intentionally not approved):
```json
{"sources":[{"id":"company-news-1","employer":"Example employer","province":"ON","kind":"website","url":"https://example.com/news","permission":"pending","permission_evidence":""}]}
```
For a hiring_json source, use a permitted endpoint/export normalized to {"jobs":[{"id":"stable-id","province":"ON","title":"Automation engineer","city":"Brampton","url":"https://example.com/job","published":"2026-12-01"}]}. Provider-specific adapters and registry research remain to be done. Never mark a source approved without verifying commercial collection/reuse permission and recording evidence. A robots allowance is not itself permission. Indeed, LinkedIn and Job Bank remain pending. No live company URLs are verified in this pilot.

First run establishes the baseline; subsequent runs report new material text and posting changes. Reports and state live in the existing results directory. Source errors preserve earlier successful baselines. Keyword signals and cross-lane matches are hypotheses, not confirmation. Current pilot does not yet deduplicate postings across providers, reconcile the lifecycle register, implement all source adapters or detect material deletions from corporate pages. The 500-company target has been cancelled. The lifecycle worklist covers all records returned by the public archive/dossier loaders, with no company cap. It is a review queue, not an automatically approved source registry.

Run the uncapped worklist: python gta_lifecycle_organization_registry.py --results "PATH_TO_GTA_RADAR_RESULTS". Output: COMPANY_ORGANIZATION_REVIEW.json. Review all document and project rows, resolve organization names and official domains, and populate COMPANY_CHANGE_SOURCES.json only for verified permitted endpoints. This still requires manual enrichment of prose, tables, aliases and website permissions. The full runner refreshes the worklist before the change stage; historical review does neither.

Tests: python -m unittest discover -s tests -p test_company_change_daily.py; python -m unittest discover -s tests -p test_lifecycle_organization_registry.py
Manual run: python gta_company_change_daily.py --results "PATH_TO_GTA_RADAR_RESULTS"
Full runner invokes it on live runs, not historical skip-collection runs. Confirm Windows installation and 08:30 local task independently. Do not merge/deploy before review and validation.

## Bulk endpoint discovery
The existing organization stage also writes COMPANY_ENDPOINT_DISCOVERY.json. It evaluates all candidate labels, matches only URLs already present in linked evidence or exact-name manual endpoint records, and can ingest a local COMPANY_LICENSED_DIRECTORY_EVIDENCE.json with an organizations array containing name, website, careers (optional), and evidence fields. This import is not a live directory client. Wikidata CC0 data is one possible source for future enrichment (https://www.wikidata.org/wiki/Wikidata:Data_access); no external directory queries are made by this implementation. The result is a prioritized review queue, not verified company identity, permitted access, or active job listings. No third-party company website is fetched by discovery. Existing approved-source collection and 08:30 scheduling are unchanged. No provider subscription required.
