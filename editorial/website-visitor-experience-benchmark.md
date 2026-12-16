# ComIntel visitor-experience acceptance benchmark

Established 2026-12-15 (Toronto), from the visitor audit supplied by the owner and the follow-up implementation audit. Original subjective baseline: 6.8/10; follow-up estimate: 7.5/10. These are not measured usability results.

## Purpose and owner constraints
Help Ontario suppliers, contractors and business-development teams find who may buy, what they may need, when buying could occur, and how to approach them. Prioritize the Greater Golden Horseshoe while retaining Ontario coverage. Keep publicly accessible research and the new visitor tools free. Do not publish subscription plans, prices, payment prompts or paid membership offers. No unverified leads, invented values, misleading buyer contacts, or images that misrepresent construction. Preserve existing canonical project URLs and source-reviewed content.

## Acceptance rules
A code commit is not completion. Record each item's evidence and distinguish:
- Outstanding: no implementation.
- Partial: only part of acceptance criteria satisfied.
- In review: branch/PR exists; not yet validated.
- Validated: relevant automated tests pass against the current production base.
- Deployed: successful production deployment and asset checks.
- Verified: deployed behavior tested against acceptance criteria on the public site.
Only call a visitor-facing item complete when verified. Use exact dates, PRs, deployment runs, and test evidence. Do not equate a green deployment with functional browser verification. Acknowledge blockers and do not repeat a stale result as a new accomplishment.

## Fixed acceptance checklist
| ID | Requirement | Acceptance evidence | Baseline status on 2026-12-15 |
|---|---|---|---|
| H01 | Clear headline, supplier benefit, prominent discovery and sample CTAs | Public homepage first screen | Visible / deployed |
| H02 | Four discovery paths; latest genuine projects and accurate research counts | Correct links, dynamic counts distinguish records from open bids | Partial |
| H03 | Remove redundant simulated radar and fabricated example clutter; retain genuine examples and concise method | Desktop/mobile homepage review | Outstanding |
| H04 | Company intelligence directory, owners and expansions | Source-linked company search with reconciled identities | Initial directory of approved organization labels in review; identity reconciliation outstanding |
| C01 | Standardized concise lifecycle cards with stage, financial basis, recent update and supplier topics | Representative visual checks; no prominent unavailable-value placeholder | Deployed; browser review pending |
| C02 | Recommended supplier action on card without opening full research | Actual next step visible and grounded | Partial |
| C03 | Best representative photo: exact project first, then relevant facility/network, owner building or related infrastructure; source, date, credit and reuse rights; explicitly identify context images | Actual rendered photo, correct relevance and qualification; missing photo graceful | Expanded contextual photography in review; coverage and production rendering not yet verified |
| C04 | Eight distinct commercial readiness categories | Open/restricted tenders, early-stage, supplier qualification, subcontracting, maintenance, monitoring, closed/awarded; no unsupported opportunity assertions | Partial |
| F01 | Company, project, municipality and lifecycle stage search | Functional combined-filter and reset tests | Deployed; browser verification pending |
| F02 | Supplier/product/service and independent commercial-readiness filters | Grounded multi-topic matches, honest uncertainty labels | 14 topic categories deployed; readiness partial |
| F03 | Regional market, project-scale amount range, research depth, recency and contact filters | Known geography, qualified amount boundaries, unknown values excluded, combined filters and saved searches | Recency/contact deployed; regional/value/depth in review |
| P01 | Commercial-first project profile | Executive summary, recent change, financial context, equipment/packages, owner/contractor/contact, timeline, next action and sources | Template deployed; public layout verification pending |
| P02 | Buyer/contact-role classification and current procurement routes | Separate procurement buyer, supplier portal, prime contractor, corporate contact, planning/regulatory contacts | Partial |
| P03 | Financial enrichment and audit | Total project cost, estimate, funding, awards, spending to date separately labelled, source/date/basis; no funding counted as project investment | 14 dossiers enriched; database-wide audit outstanding |
| A01 | Real downloadable sample and spreadsheet-compatible export without registration | Working public downloads, source-linked dated examples | Deployment successful in PR 606; public behavior pending |
| A02 | Tailored inquiry details and consistent CTA | Company, work email, supplied products/services, market, requested research; truthful delivery | Email draft only; direct submission outstanding |
| A03 | Secure direct inquiry submission | Approved backend, privacy/consent, actual delivery and confirmation; no fake success | Blocked on backend selection/configuration |
| A04 | Business credibility and commercial services pages | Clear factual claims and contact route; no pricing or paid plans | Outstanding |
| R01 | Local watchlist and saved searches | Save/remove/reload/restore/clear; privacy disclosure | Deployment successful in PR 606; browser verification pending |
| R02 | On-demand personalized 7-day briefing and full filtered CSV | Actual publication dates; source URLs and financial qualifications; exclude tracking-only; export matches all filters | Integration in review |
| R03 | Automated personalized daily briefings and milestone notifications | Consent, account/backend, opt-out and reliable delivery | Outstanding; no email alerts activated |
| R04 | Custom company and competitor monitoring, CRM integration | Defined workflow and reliable source evidence | Deferred pending validated core functionality |
| T01 | Pagination/incremental display and crawlable project URLs | No lost records in search/export; accessible navigation; no SEO regression | Outstanding |
| T02 | Useful server-rendered homepage initial results | Real approved records before client JS, date/status distinction | Outstanding |
| T03 | Unified navigation and improved industry/city directory | Consistent labels/routes; organized specialist and market discovery | Partial |
| T04 | Separate source, publication, update and verification dates; ledger validation | Accurate Toronto display, no fake freshness, source trail | Source/publication and ledger deployed; verification partial |
| T05 | Responsive layout, concise cards, contextual warnings | Desktop/mobile visual checks and keyboard/accessibility tests | Partial |
| T06 | Measured page-speed and accessibility audit | Document test device/browser, metrics, issues and corrective changes | Outstanding |

## Evidence log (initial)
- PR 602: merged; deployment succeeded. Corrected 18 missing December 15 publication events and financial presentation.
- PR 603: merged; deployment succeeded. Fourteen financial disclosures across the original project dossiers; not a full data audit.
- PR 604: merged; both test suites and deployment succeeded. Published three photo assets, customer-first homepage, supplier filters and profile generator.
- PR 606: merged at 1e0454a1b5f20bc5b26a809460aae2a42424e47e after both suites passed; Pages run 49696578414 succeeded and listed sample-intelligence-report.html, sample-intelligence-report.csv and three JPGs. Public web retrieval still showed older content, so actual downloads and browser interactions are not marked verified.
- PR 607: tests passed on its former base; needs reconciliation with PR 606. Current integration includes additional filter acceptance tests.
- PR 601: older SEO directory changes not merged; reconcile before any integration.

Update evidence and statuses when work is actually validated. Do not add subscription pricing to the public website.

## Photography policy clarification — December 15, 2026 (Toronto)
Owner approved representative imagery when an exact project photograph is unavailable. Match exact project/facility first, then relevant network, scope-specific infrastructure or explicitly named municipal owner. Do not use a municipal owner image for an unrelated private project merely because it shares a city. A representative photograph must name what it really depicts and say that it is not the actual project or current construction. Use commercially reusable images with source, creator, license and date (or upload date if capture date is unknown). Do not fabricate images, project progress or procurement evidence. Missing assets must not block research publication. Measure coverage in build logs and keep expanding the curated library.

## Commercial intelligence priority — December 15, 2026
Owner instructed that photography is secondary within this website improvement exercise. The attached original visitor-experience audit remains the fixed scope. Do not expand into separate collection, corporate monitoring or project research campaigns as part of this benchmark. Initial organization directory uses only already approved project-brief labels and does not publish review-only internal candidate identities. Distinguish exact labels from reconciled legal entities. No automatic buyer attribution or promotion of internal company records.

## Website conversion priority
The original audit's Section 8 (customer conversion, baseline 4/10) remains an outstanding major issue. PR 616 passed both suites and merged; production verification pending. This package implements business credibility and research services pages, adds intelligence type to the inquiry draft, and supplies a consistent inquiry CTA on project profiles and detailed dossiers. Direct submission remains blocked on an approved working backend; do not claim a draft is a submitted inquiry. No subscription or payment features. Validate deployment and actual browser behavior before declaring completion.

## Homepage snapshot acceptance (H02/T02)
PR 617 passed both suites and merged; deployment verification outstanding. This package uses the same approved public corpus and counts as the lifecycle directory, adds a direct company discovery route and renders up to six dated procurement records into the assembled homepage before JavaScript. If the live feed fails, preserve the dated snapshot and clearly state that interactive filters are unavailable. No new research collection and no simulated data. This is build-time rendering, not live backend confirmation. Verify public output and no-JavaScript behavior.

## Visitor acceptance testing
PR 618 passed both automated suites and merged. Public text retrieval confirms current lifecycle advanced filters, contact roles, and visible next actions; sample links visible. Chromium acceptance suite added for assembled preview and opt-in production mode. It exercises homepage/no-JS, filters, incremental display, saved searches, CSV and sample download, company research, and collects desktop/mobile axe diagnostics and screenshots. Third-party dependencies blocked; preview timing is not a production page-speed measurement. No passing results claimed before workflow evidence. Direct submission, full financial data audit and production performance testing remain open.

## Browser baseline and corrections — December 15, 2026
PR 619 passed 9/9 assembled-preview browser scenarios and Radar tests (runs 49707189602 and 49707189641); merged. At 1366px and 390px all five measured pages had document widths equal to the viewport. The accessibility diagnostics are NOT a clean pass: homepage contrast flagged 683 desktop / 680 mobile nodes; sample form contrast flagged three nodes at each viewport; continuous-text link distinction flagged 8 lifecycle, 7 sample, 6 research and 7 organization nodes per viewport. The lifecycle directory HTML transfer was approximately 3.56 MB in the intercepted preview; production performance remains unmeasured. This correction unifies primary navigation and adjusts foreground colors and prose-link underlines. Re-run browser diagnostics and compare actual counts before acceptance. No new product features.

## First accessibility correction retest and payload optimization
PR 620 initial browser run 49710942003 measured zero flagged nodes on the lifecycle, request-sample, research and organization pages at both tested widths. Homepage contrast fell from 683 to 32 desktop nodes and 680 to 31 mobile nodes; no horizontal overflow. These results belong to the assembled preview and are not a full accessibility certification. Integration run 49710941861 failed because an obsolete homepage navigation assertion expected the removed Who it's for link. The assertion now checks the new service and company routes while requiring the original audience section. Further contrast corrections and a compact normalized directory search index are committed, awaiting new validation. All unique normalized words are retained; exact substring-word AND search behavior and full source profiles are preserved. Compare lifecycle transfer bytes against the 3,561,440-byte initial correction baseline; do not assert a reduction before measurement.

## Compact search retest
Browser run 49711558480 passed all ten scenarios on the assembled preview. Lifecycle HTML transfer measured 2,406,061 bytes versus 3,561,440 bytes (32.4% reduction); desktop DOMContentLoaded 326 ms versus 395 ms, mobile 326 ms versus 410 ms, intercepted local preview only. Four other-page accessibility checks remain clear at both widths; homepage contrast 28 nodes at each viewport. Full selector diagnostics informed the final targeted CSS corrections. Integration run 49711558608 failed the old verbatim-cased dossier text assertion; replaced with an assertion that all specialist search words survive. Full-corpus equivalence and final accessibility retest still pending; no production verification claimed.

## Final browser and archive evidence
Runs 49711871215 and 49711871213 passed. All ten browser scenarios passed; all five pages at 1366px and 390px had zero flagged axe violations in selected checks and no horizontal overflow. Lifecycle transfer 2,406,061 bytes; compact dossier index 595,146 bytes versus 1,663,605 bytes, all normalized words preserved. Radar run 49711871150 failed only on Windows console encoding of the diagnostic arrow after the search assertions; ASCII diagnostic fix committed. These are assembled-preview results, not full certification or production measurements. Close PR 620 after final checks; reassess the original customer-facing audit as a whole instead of extending the technical optimization exercise.
