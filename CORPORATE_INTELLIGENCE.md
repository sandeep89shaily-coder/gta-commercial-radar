# Corporate intelligence pilot (Ontario)
 
Review-only collector; not an open tender feed. Does not modify municipal collectors, lifecycle records, or website content.

## Run locally

PowerShell from the repository root:

```powershell
python gta_corporate_intelligence_collector.py --self-test
python -m unittest discover -s tests -p test_corporate_intelligence_collector.py -v
$env:SEC_USER_AGENT = "ComIntel YOUR_REAL_CONTACT_EMAIL"
python gta_corporate_intelligence_collector.py --results ".\corporate-review" --days 14
```

Replace YOUR_REAL_CONTACT_EMAIL with a monitored real contact email. Use the same results directory for incremental runs. The initial watchlist is a set of ticker candidates; unresolved and obsolete tickers are reported and must be reconciled. For a focused smoke run supply `--tickers GM F MGA AEM`. Do not run simultaneous collectors in the same results directory. Do not place review artifacts under website/.

Outputs:
- GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv: persistent candidate signals.
- GTA_RADAR_CORPORATE_NEW_SIGNALS.csv: signals discovered in this run.
- GTA_RADAR_CORPORATE_LEDGER.json: processed accession IDs and evidence.
- GTA_RADAR_CORPORATE_STATUS.json: coverage, errors and unresolved tickers.

## Source and review rules

SEC official company ticker map, submissions API and filing archives. Sequential requests below SEC's published limit; stop and investigate access failures. No bypass. See https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data and https://www.sec.gov/search-filings/edgar-application-programming-interfaces.

Reads primary documents plus local HTML/text EX-99, EX-10 and EX-96 exhibits from official SEC filing index tables, including amended forms. PDF/image/nonlocal exhibits and exhibit caps are reported as coverage gaps; incomplete accessions are retried within the requested date window. SEC 403/429 or access denial stops collection. The v2 ledger revisits v1 accessions within the window and records per-document completion. No claim of exhaustive discovery; Ontario place names may be ambiguous. Candidate signal excerpts are internal review evidence, not verified facts or content licensed for republication. Do not equate a filing date to a project announcement date.

For each signal confirm location, company, project stage, date and amount in issuer evidence; check existing lifecycle register by owner/project/location; update an existing ID before creating a new project. Never infer a confirmed open supplier package from a capital plan. Preserve the original filing URL. Validate public business contacts separately. Store verified facts in existing research workflow; do not automatically publish excerpts.

RSS sources (TMX Newsfile, GlobeNewswire, issuer investor relations): endpoint and commercial-use terms must be verified prior to enabling. https://www.newsfilecorp.com/search and https://www.globenewswire.com/rss/list are directories, not configured XML feeds. SEDAR+ public website automation is excluded under https://systems.securities-administrators.ca/terms-of-use/; investigate licensed CSA distribution services without committing funds.

## Release gates

1. Run offline smoke checks and a live SEC pilot with a valid user agent; inspect status and evidence.
2. Validate new exhibit discovery against real SEC filings, add PDF handling where permitted, and expand verified Ontario issuer watchlist (target 700, not yet reached).
3. Enable only authorized RSS endpoints and test source health.
4. Implement lifecycle matching and existing daily-run orchestration after reviewing schemas; ensure failures preserve old data and do not mark projects removed.
5. Review facts and publish via existing approval workflow. No automatic public deployment from this pilot.

Offline smoke and mocked regression tests are included; no executed test or live run is asserted by this commit.
