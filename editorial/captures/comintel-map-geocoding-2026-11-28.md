# ComIntel public map geocoding review — 2026-11-28

Purpose: replace municipal-centroid pins with address/facility-level coordinates only where a public map feature matches the actual opportunity address or facility. Coordinates are WGS84 latitude/longitude. The other 17 municipality-level points remain approximate; no interpolation or guessed street-number geocoding was used.

| Record ID | Opportunity / civic address | Latitude | Longitude | Coordinate evidence |
|---|---|---:|---:|---|
| canadabuys:cb-353-35065580 | 2000 Beaver Creek Drive | 44.96192 | -79.29856 | [Mapcarta / OpenStreetMap — Beaver Creek Institution, 2000 Beaver Creek Drive](https://mapcarta.com/W430208302) |
| vaughan-planning:op-26-005 | 8000 Bathurst St | 43.815882 | -79.452004 | [York Region YorkMaps address directory — 8000 Bathurst Street](https://ww4.yorkmaps.ca/locateit/AddressDirectory/Vaughan/Bathurst-/index.html) |
| brampton-building-permit:26-196369-000-00 | 330 Balmoral Dr | 43.71133 | -79.71117 | [Mapcarta / OpenStreetMap — St. John Fisher Catholic School, 330 Balmoral Drive](https://mapcarta.com/W97303144) |
| ontario-ero:025-0211 | 130 Belfield Rd | 43.70262 | -79.57539 | [Mapcarta / OpenStreetMap — Manac industrial building, 130 Belfield Road](https://mapcarta.com/W58745912) |
| opening:miniso-land-eaton-centre | 220 Yonge Street, CF Toronto Eaton Centre | 43.6542 | -79.3808 | [Mapcarta / OpenStreetMap — CF Toronto Eaton Centre, 220 Yonge Street](https://mapcarta.com/26953820) |

## Evidence and limitations
- Beaver Creek Institution: Mapcarta identifies 2000 Beaver Creek Drive and gives the OSM feature coordinate; this is a facility point, not a particular delivery dock.
- 8000 Bathurst Street: York Region YorkMaps address directory returns the exact civic address and coordinate.
- St. John Fisher Catholic School: Mapcarta identifies 330 Balmoral Drive and the school building feature; the point represents the school facility.
- Manac: Mapcarta identifies the industrial building at 130 Belfield Road; the point represents the facility, not the precise stormwater equipment location.
- CF Toronto Eaton Centre: Mapcarta identifies 220 Yonge Street and the mall building feature; the point represents the complex, not the exact MINISO tenant entrance.

Mapcarta coordinates are derived from OpenStreetMap and are not a municipal survey. YorkMaps is a York Region address-directory source. These are suitable for site-level browsing, not cadastral or construction staking. The remaining municipality-level pins must stay visually qualified until a matching address/building feature is found.
