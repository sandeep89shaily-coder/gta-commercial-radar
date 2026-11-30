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
