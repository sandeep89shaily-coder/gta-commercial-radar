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

Reads primary documents plus local HTML/text EX-99, EX-10 and EX-96 exhibits from official SEC filing index tables, including amended forms. Local PDF exhibits are processed using pypdf (up to 250 pages and 250,000 extracted characters per page; existing 25 MB download limit). Evidence retains one-based PDF page numbers. Scanned/blank pages, encrypted or unreadable documents, image/nonlocal exhibits and extraction caps are reported as coverage gaps; incomplete accessions are retried within the requested date window. SEC 403/429 or access denial stops collection. The v2 ledger revisits v1 accessions within the window and records per-document completion. No claim of exhaustive discovery; Ontario place names may be ambiguous. Candidate signal excerpts are internal review evidence, not verified facts or content licensed for republication. Do not equate a filing date to a project announcement date.

For each signal confirm location, company, project stage, date and amount in issuer evidence; check existing lifecycle register by owner/project/location; update an existing ID before creating a new project. Never infer a confirmed open supplier package from a capital plan. Preserve the original filing URL. Validate public business contacts separately. Store verified facts in existing research workflow; do not automatically publish excerpts.

RSS sources (TMX Newsfile, GlobeNewswire, issuer investor relations): endpoint and commercial-use terms must be verified prior to enabling. https://www.newsfilecorp.com/search and https://www.globenewswire.com/rss/list are directories, not configured XML feeds. SEDAR+ public website automation is excluded under https://systems.securities-administrators.ca/terms-of-use/; investigate licensed CSA distribution services without committing funds.

## Release gates

1. Run offline smoke checks and a live SEC pilot with a valid user agent; inspect status and evidence.
2. Validate new exhibit discovery against real SEC filings, validate bounded PDF extraction against representative real filings, and expand verified Ontario issuer watchlist (target 700, not yet reached).
3. Enable only authorized RSS endpoints and test source health.
4. Implement lifecycle matching and existing daily-run orchestration after reviewing schemas; ensure failures preserve old data and do not mark projects removed.
5. Review facts and publish via existing approval workflow. No automatic public deployment from this pilot.

Offline smoke and mocked regression tests are included; no executed test or live run is asserted by this commit.

## Expanded candidate register and batch operation

`corporate_intelligence_watchlist.csv` contains 459 distinct ticker candidates across eight sectors. These are neither 459 verified issuers nor 459 Ontario facilities. Some symbols can be stale, acquired, foreign-only, or unrelated to Ontario. Resolve against the SEC ticker map, confirm legal entity/CIK, and verify Ontario operations using issuer evidence. Do not count aliases as unique issuers. No automatic publication.

For manual troubleshooting only, run one 50-symbol batch at a time, retaining the same ledger. The integrated daily runner does not use these batches:

```powershell
python gta_corporate_intelligence_collector.py --results ".\corporate-review" --days 14 --watchlist corporate_intelligence_watchlist.csv --batch-index 0 --batch-size 50
```

When using the optional manual batch command, full candidate coverage requires ten batches (indices 0 through 9 at batch size 50). Use `--sector industrial_manufacturing` for a sector-only batch; indices are relative to that selection. Omit both batch arguments to scan the entire selected watchlist in one run. The per-run status and new-signals CSV describe only the selected batch when batching; the review queue and ledger accumulate across batches. Do not run batches concurrently. Unresolved tickers require identity review. The 700 verified-company goal remains outstanding.

`corporate_intelligence_sources.json` is a rights/status register, not an active RSS adapter. TMX Newsfile, GlobeNewswire, SEDAR+ DDS and issuer feeds are disabled pending documented source permissions; no RSS connections were made or subscriptions purchased. Contact providers to establish pricing and terms for automated commercial intelligence, derived facts, retention and public summaries.

## Canadian operator discovery and lifecycle review

The separate `corporate_canadian_operator_candidates.csv` has 181 organization names, including private operators, utilities, real estate owners, and mining/manufacturing candidates. Some names overlap SEC tickers, represent subsidiaries, or may reflect former corporate names. They are research candidates, not current verified companies, and must not be added to the SEC ticker count as unique issuers. No claim that any named company lacks SEC filings. Resolve current identity and Ontario project/asset from official sources; establish permitted disclosure channels before automation.

After collecting SEC evidence, run:

```powershell
python gta_corporate_lifecycle_review.py --results ".\corporate-review"
python -m unittest discover -s tests -p "test_corporate*.py" -v
```

The review module reuses `gta_lifecycle_public_review.load_projects`, which loads the private 100-project baseline if installed, or the 50-seed fallback, plus the existing expansion register. The output `GTA_RADAR_CORPORATE_LIFECYCLE_REVIEW.json` reports actual loaded registry count and baseline coverage. Exact source URLs or specific location plus distinctive name evidence produce candidate matches only; unmatched signals require research, not automatic creation. Existing-project candidates appear first, and no lifecycle ID is assigned without verification. No change to the existing registry or public site. The five new lifecycle tests are written, not yet executed.

## Optional integrated daily lane

The standard runner now calls `gta_corporate_daily.run_daily` after the lifecycle review. The corporate lane is disabled by default until testing and live validation. On the Toronto-time Windows machine, ensure Python IANA timezone data is installed (if missing, `python -m pip install tzdata`). After validation, set the following in the PowerShell session before launching the existing runner:

```powershell
$env:SEC_USER_AGENT = "ComIntel YOUR_REAL_CONTACT_EMAIL"
$env:COMINTEL_CORPORATE_ENABLE = "1"
.\RUN_GTA_RADAR_TODAY.bat --no-paid-ai
```

The entire ticker register is attempted once per Toronto calendar day (currently 459 candidates; new rows are picked up automatically), using a 30-day filing lookback. There is no multi-day rotation or fixed ticker cap in the daily lane. Previously completed filing documents are skipped, and duplicate CIKs are consolidated within the run. Source requests remain sequential and subject to SEC access limits. The initial run can take longer than incremental runs. Access holds or unresolved symbols are not represented as full coverage. Sequential repeated runs reuse that day's status; do not run concurrent collectors. Failed or interrupted same-day runs are held rather than automatically retried. The daily lane writes inside `GTA_RADAR_RESULTS/CORPORATE_INTELLIGENCE_REVIEW` and adds review artifacts and status to the existing internal ZIP archive. Source access holds, missing timezone data and missing contact are explicit statuses. No auto-publication or paid requests; corporate failure does not gate the municipal run. Four additional mocked daily tests are included. No live run is claimed.

## Windows standalone live acceptance

After this revision is installed, confirm that the public contact mailbox listed on ComIntel's website is monitored. From PowerShell in the repository folder, use a private results folder outside the public website:

```powershell
$env:SEC_USER_AGENT = "ComIntel info@comintel.ca"
.\RUN_CORPORATE_SEC_REVIEW.bat "$env:USERPROFILE\Desktop\ComIntel_SEC_Pilot" --pilot
```

The optional pilot checks six issuers and runs offline corporate tests first. It does not enable the daily runner. Inspect `GTA_RADAR_CORPORATE_STATUS.json`, including access holds, document counts and unresolved tickers. A passing offline test is not evidence that the SEC connection works. After confirming live access, omit `--pilot` to collect the entire register. Keep the same full-scan directory for incremental runs. Only enable the integrated daily lane once live evidence is reviewed. No live collection performed by this change.

PDF text matching is review-only: layout, figures and tables can be misread, and no OCR is performed. Incomplete documents remain eligible for retry within the lookback. Analysts must consult the original page before asserting commercial facts. Synthetic PDF regression fixtures are included; no real PDF collection test is claimed.
