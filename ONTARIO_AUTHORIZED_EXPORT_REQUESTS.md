# Ontario municipal data recovery — request worklist
As of December 1, 2026. These are prepared requests, not sent correspondence or permissions. Do not enable publication from any reply until its scope, terms and source are reviewed.

| Municipality | Official contact route | Request |
|---|---|---|
| Kingston | contactus@cityofkingston.ca; Planning and Development, 613-546-4291 | Working public CSV/download or replacement endpoint for active planning applications and building permits; both collector endpoints returned HTTP 503. |
| Belleville | GIS@belleville.ca | Written authorization for a non-personal planning export and attributed commercial factual summaries; website terms restrict commercial reuse. |
| Bradford West Gwillimbury | [GIS Data Agreement route](https://www.townofbwg.com/living-in-bwg/interactive-web-apps-and-static-maps/) | Tabular Growth Services Hub planning and building permit export; confirm reuse conditions. |
| Thunder Bay | [Request a Dataset](https://www.thunderbay.ca/city-hall/thunder-bay-open-data/) | Authorized building permits CSV or alternative accessible service; existing ArcGIS endpoint returned HTTP 403. |
| Quinte West | [Development inquiries](https://quintewest.ca/planning-development-business/general-development-inquiries/) | Exact development application map dataset and approved CSV/API with reuse terms. |

## Request text (adapt to each row)
Hello,

I am working on ComIntel (https://comintel.ca), an Ontario commercial and industrial project intelligence platform. We are seeking an authorized, machine-readable export of public non-residential planning applications and building permits to identify upcoming projects and summarize their public factual status.

Could you please direct us to an approved CSV download, API, or periodic export, and confirm applicable terms for read-only automated retrieval and attributed commercial reuse of factual project summaries? Where possible, please include application/permit number, project site address, public non-personal scope description, use/work type, current status, application/issue/status-change dates, and published valuation. Please exclude personal applicant details, private contact information, inspectors, fee details, and other restricted fields.

We would respect your access limits and attribution requirements. If regular data access requires an agreement or application, please let us know the appropriate process.

Thank you,
ComIntel

## Authorized snapshot intake
Place the approved CSV and a reviewed column-mapping JSON in the existing workspace folder `ONTARIO_AUTHORIZED_INPUTS`. Add one manifest entry per dataset, for example:

```json
[
  {
    "city": "Kingston",
    "format": "csv",
    "authorized": true,
    "rights_evidence": "REPLACE with actual dated permission or verified applicable open licence reference",
    "snapshot": "kingston-approved.csv",
    "mapping": "kingston-mapping.json"
  }
]
```

The mapping must identify the actual CSV headers, e.g. `{"id":"PermitNumber","address":"Address","description":"Scope","category":"UseType","status":"Status","application_date":"ApplicationDate","issue_date":"IssueDate","value":"Valuation"}`. Example only: do not assume the publisher uses these headers. Kingston, Belleville, Bradford and Quinte West require an explicit mapping; Thunder Bay supports its previously verified permit field names or a reviewed custom mapping. Quinte West requires format=csv to distinguish its notice route. All snapshots remain internal research evidence, not live collection, verified first publication or approved leads. Do not insert an actual approval placeholder into a production manifest.

## Official evidence
- Kingston: https://www.cityofkingston.ca/building-and-renovating/building-permits/ and https://www.cityofkingston.ca/council-and-city-administration/contact-us/in-person-and-online-services/ and https://api.cityofkingston.ca/gis_unfed/rest/services/Planning/PlanningApplications_FGDB/MapServer .
- Belleville: https://www.belleville.ca/council-and-administration/city-policies/terms-of-use/ ; see operational access register.
- Bradford: https://www.townofbwg.com/living-in-bwg/interactive-web-apps-and-static-maps/
- Thunder Bay: https://www.thunderbay.ca/city-hall/thunder-bay-open-data/
- Quinte West: https://quintewest.ca/quinte-west-maps/ and https://quintewest.ca/planning-development-business/general-development-inquiries/ .

## Shared Oxford County export (Woodstock, Ingersoll, Tillsonburg)

The County's [GIS data request terms](https://www.oxfordcounty.ca/services-for-you/mapping/data-requests/) require express permission for commercial products and restrict external posting. Contact planning@oxfordcounty.ca and the GIS team at gis@oxfordcounty.ca for a permitted public, non-personal planning export. The generic open-data catalogue does not prove the specific industrial development or draft-plan layers are licensed. Do not query or publish them automatically until the applicable rights and access are confirmed.

A single approved county CSV can now be referenced by three manifest entries, one per municipality, each with `format: csv` and an explicit `municipality` column mapping in addition to the required ID, address, description, category and status mapping. Only exact case-insensitive municipality names are accepted; other or blank municipalities are excluded. A county file must not be relabelled as a municipality-wide file. The existing dated text-index intake remains available. Snapshot records are review-only, not live collection or verified first-publication dates.

## Innisfil monthly building permit reports (December 1, 2026)

The [Town's official report page](https://www.innisfil.ca/government-administration/plans-reports-strategies/building-permit-reports) links to the [monthly permit index](https://eservices.innisfil.ca/BuildingIssuedReports). October 2026 is the latest listed report on review; the [actual monthly table](https://eservices.innisfil.ca/BuildingIssuedReports/GetReport/10/2026) provides permit number, address, title, status, issue date, proposed use, construction value and area. January–October index totals: 57 ICI permits and CAD 34,835,977 reported ICI construction value (aggregate, not qualified leads). The November report was not verified. Robots and source-specific reuse terms remain unresolved; do not automate collection or reproduce the reports until authorized.

Once a CSV export or permitted local conversion is available, use an authorized manifest entry with city Innisfil, format csv, the exact monthly report URL in url, and a mapping for id (Permit #), address (Address), description (Title), category (Proposed Use), status (Status *), issue_date (Date Issued) and optional value (Construction Value). The adapter verifies the exact host/path, report month, issue date and permit identity, keeps only issued non-residential candidates for review, and never treats an issue date as public disclosure. Retain the existing planning register route separately. Contact buildingpermit@innisfil.ca for an approved export and recurring access terms.

Kingston and Innisfil's public quarterly planning-data summaries under Ontario Regulation 73/23 contain aggregate counts, not project identities. Do not convert them into individual opportunities. Kingston's official DASH portal and planning notices are separate research routes; terms and export access remain unverified. See https://www.cityofkingston.ca/planning-and-development/development-applications/ and https://www.innisfil.ca/building-development/planning-development/proposed-developments.

## Ontario Builds licensed snapshot fallback (December 1, 2026)

Live acceptance run 46742745303 failed with a robots restriction. Do not bypass it. The official [catalogue](https://open.canada.ca/data/en/dataset/aefd72d3-f67c-44ed-b017-b74e7ecd9258) identifies the English Communities CSV (resource 36f92c5b-0c8b-4a4b-b4c5-d15a43894297) under the Open Government Licence – Ontario. A permitted ordinary publisher download can be imported offline. Verify the actual current resource URL and licence at acquisition; do not assume the catalogue's cached version is current.

Create a JSON manifest beside the CSV containing authorized=true, licence_url=https://www.ontario.ca/page/open-government-licence-ontario, actual rights_evidence, exact source_url from the catalogue, download_date (ISO), snapshot (relative filename), and sha256 of the downloaded bytes. On Windows, Get-FileHash -Algorithm SHA256 can calculate the digest; use lowercase hex. Run python gta_ontario_infrastructure_reference.py --output <reference-output> --snapshot-manifest <manifest.json>. Output is isolated in AUTHORIZED_SNAPSHOT and cannot overwrite automated live status. The source version and acquisition date are not project publication dates. Do not use placeholder attestations. No new live municipal coverage or publication is implied.
