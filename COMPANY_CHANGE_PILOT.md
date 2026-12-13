# Company change intelligence pilot

Closes no issues until acceptance; related #562 and #563. Both collectors are one stage of the full desktop runner; no new scheduler. Results are review-only, not public project records. Ontario only, no Alberta, no paid AI.

Create COMPANY_CHANGE_SOURCES.json in the existing GTA_RADAR_RESULTS directory (not in the tracked code checkout). Example schema (fictional URL, intentionally not approved):
```json
{"sources":[{"id":"company-news-1","employer":"Example employer","province":"ON","kind":"website","url":"https://example.com/news","permission":"pending","permission_evidence":""}]}
```
For a hiring_json source, use a permitted endpoint/export normalized to {"jobs":[{"id":"stable-id","province":"ON","title":"Automation engineer","city":"Brampton","url":"https://example.com/job","published":"2026-12-01"}]}. Provider-specific adapters and registry research remain to be done. Never mark a source approved without verifying commercial collection/reuse permission and recording evidence. A robots allowance is not itself permission. Indeed, LinkedIn and Job Bank remain pending. No live company URLs are verified in this pilot.

First run establishes the baseline; subsequent runs report new material text and posting changes. Reports and state live in the existing results directory. Source errors preserve earlier successful baselines. Keyword signals and cross-lane matches are hypotheses, not confirmation. Current pilot does not yet deduplicate postings across providers, reconcile the lifecycle register, implement all source adapters or detect material deletions from corporate pages. It does not include the 500-company registry; target is 500, not measured coverage.

Test: python -m unittest discover -s tests -p test_company_change_daily.py
Manual run: python gta_company_change_daily.py --results "PATH_TO_GTA_RADAR_RESULTS"
Full runner invokes it on live runs, not historical skip-collection runs. Confirm Windows installation and 08:30 local task independently. Do not merge/deploy before review and validation.
