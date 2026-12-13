# Federal grants and contributions: free commercial intelligence source

Official dataset: https://open.canada.ca/data/en/dataset/432527ab-7aac-45b5-81d6-7597107a7013

CSV: https://open.canada.ca/data/dataset/432527ab-7aac-45b5-81d6-7597107a7013/resource/1d15a62f-5656-49ad-8c88-f40ce689d831/download/grants.csv

Licence: https://open.canada.ca/en/open-government-licence-canada/ . Preserve attribution. Official metadata reports approximately 2.5 GB; do not download the entire file every daily run. This initial offline importer streams a locally downloaded snapshot. Filter by for-profit organizations with Ontario recipient addresses, agreement/amendment dates and commercial/industrial keywords. Recipient location is NOT project location. Agreement value is NOT total project capex, and amendments must not be summed as incremental awards. Dates are agreement events, NOT publication dates. Review current project location, scope, status, direct source record and lifecycle ID separately. No auto-publication. No paid service.

```powershell
python gta_federal_grant_intelligence.py --csv "C:\Data\grants.csv" --results "C:\Data\GrantReview" --days 365
```

Four synthetic offline tests; full real CSV, live feed, delta downloads and daily integration not yet validated. Existing Ontario Newsroom and FedDev collectors remain unchanged.
