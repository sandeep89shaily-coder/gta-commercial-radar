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
