# Free-source daily review
The standard daily runner now has an independent free-source lane. It is disabled by default pending live validation. It never purchases services, publishes candidates, or changes lifecycle IDs.

On the existing Windows computer (PowerShell, repository root), after installing the merged revision:

```powershell
$env:COMINTEL_FREE_SOURCES_ENABLE = "1"
$env:COMINTEL_FEDERAL_NEWS_ENABLE = "1"
.\RUN_GTA_RADAR_TODAY.bat --no-paid-ai
```

The second variable enables the eight federal Atom endpoints. The SEC lane is separately configured as documented in CORPORATE_INTELLIGENCE.md. Test actual source health; do not claim live coverage on the basis of offline tests.

Optional local files (download/export independently; do not place raw files in results or the public website):
- COMINTEL_GRANTS_CSV: official federal grants CSV.
- COMINTEL_LOBBYING_NORMALIZED_CSV and COMINTEL_LOBBYING_WATCHLIST_CSV: schema-validated normalized corporate-only records and organization register.
- COMINTEL_HICC_CSV and COMINTEL_HICC_MAPPING: verified infrastructure snapshot and mapping.
- COMINTEL_IAAC_CSV and COMINTEL_IAAC_MAPPING: verified assessment snapshot and mapping.

The status and review outputs are included in the internal daily ZIP (subject to existing archive size and retention rules). The once-per-Toronto-day marker prevents sequential repeated collection. Do not run concurrently. Missing inputs and failures are reported separately; no automatic cancellation or deletion, no claim of local-file freshness. The initial integration does not automatically reconcile or update lifecycle IDs; manual source review remains mandatory.

## Optional automated grants download

The official grants CSV is large. Configure a cache outside the repository and daily results, with at least 4 GB free beyond the old snapshot, for example:

```powershell
$env:COMINTEL_GRANTS_CACHE = "$env:USERPROFILE\ComIntelDataCache"
$env:COMINTEL_GRANTS_AUTO_DOWNLOAD = "1"
```

The downloader checks at most once per 24 hours, uses HTTP validators when supplied, and otherwise refreshes at most weekly. It requires Content-Length and expected CSV headers, accepts at most 4 GB, refuses cross-host redirects, and preserves the previous snapshot on failed retrieval. The cached data can still be imported after a download hold; the distinct download status must be reviewed before claiming freshness. A manually configured COMINTEL_GRANTS_CSV takes precedence. Avoid concurrent runs. No source data or cache metadata is committed or included in the normal archive. A downloaded file is header-validated, not proven complete by the publisher; the entire CSV is parsed by the importer. Live retrieval and actual schema are not confirmed. Other datasets still require explicit local exports/mappings.
