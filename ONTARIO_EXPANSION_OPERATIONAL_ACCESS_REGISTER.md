# Ontario expansion operational access register

2026-11-30 Toronto time. Evidence: https://github.com/sandeep89shaily-coder/gta-commercial-radar/actions/runs/46551672195 . All seven fixture test groups passed; live project retrieval remains unverified for all twenty municipalities.

| Source | Diagnostic | Access decision | Evidence |
|---|---|---|---|
| Ottawa development applications | Schema OK; pagination 1000 | Verify official catalogue item links to exact layer and query robots before authorizing retrieval; preserve attribution | https://ottawa.ca/en/open-data-ottawa ; https://data.urbandatacentre.ca/en/catalogue/open-ottawa-9de005-development-applications ; https://maps.ottawa.ca/arcgis/rest/services/Development_Applications/MapServer |
| Belleville development applications | Metadata OK; pagination 2000 | Hold record retrieval pending exact dataset rights and intended public exposure confirmation; never request applicant, agent, email or telephone fields | https://gis.belleville.ca/arcgis/rest/services/BV_GIS/Development_Applications/MapServer/0 ; https://www.belleville.ca/news/posts/city-of-belleville-issues-statement-regarding-privacy-matter/ |
| Kingston planning | HTTP 503 | Service availability unresolved; no bypass; retain authorized export alternative | workflow logs |
| Thunder Bay building permits | HTTP 403 | Stop automated access; authorized export alternative only until permission confirmed | workflow logs |

No automatic publication, no production changes, no paid AI. A successful metadata probe is not proof of reuse rights or live row retrieval. Next: confirm Ottawa catalogue-to-layer association and exact licence, then bounded query validation with source attribution. Other municipal offline modules require independently authorized snapshots and real-format validation.
