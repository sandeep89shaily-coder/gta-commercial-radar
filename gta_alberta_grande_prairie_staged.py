"""Staged Grande Prairie inspection-permit adapter. No network intake until rights review."""
from __future__ import annotations

import datetime as dt
import json
import re
from zoneinfo import ZoneInfo

from gta_alberta_municipal_pilot import check_robots, read_response, clean

LAYER = "https://services7.arcgis.com/2IF4itZw5lplW9PO/arcgis/rest/services/2026_Inspection_Permits/FeatureServer/0"
ITEM = "https://www.arcgis.com/home/item.html?id=6eac3f7c07904e1ab9c0f98e6b2f1884"
CATALOGUE = "https://opendata-cityofgp.hub.arcgis.com/datasets/cityofgp::2026-inspection-permits"
# Deliberately not activated: catalogue licence not specified. The County licence is
# not the City licence. A separate reviewed publisher grant is required.
RIGHTS_STATUS = "HOLD_ITEM_TERMS_REVIEW_CITY_OPEN_POLICY_CONFIRMED"
POLICY_URL = "https://cityofgp.com/sites/default/files/2022-01/policy_702.pdf"
FIELDS = ("RecordID", "PermitNumber", "PermitType", "PermitStatus", "DateIssued",
          "PermitWorkItemType", "WorkClass", "ConstructionType", "OccupancyCode",
          "VALUATION", "BuildingAreaSqMetres", "ADDRESS")
COMMERCIAL = re.compile(r"\b(?:commercial|industrial|warehouse|manufactur\w*|institutional|office|retail|"
                        r"hotel|restaurant|hospital|school|factory|refrigeration|processing plant)\b", re.I)
RESIDENTIAL = re.compile(r"\b(?:residential|single.family|dwelling|house|duplex|home.based|secondary suite)\b", re.I)


def validate_layer(meta):
    if meta.get("name") != "2026 Inspection Permits" or meta.get("objectIdField") != "RecordID":
        raise ValueError("Grande Prairie layer identity mismatch")
    field_types = {f.get("name"): f.get("type") for f in meta.get("fields", [])}
    if not set(FIELDS).issubset(field_types) or field_types["DateIssued"] != "esriFieldTypeDate":
        raise ValueError("Grande Prairie schema drift")
    return {"layer": LAYER, "item": ITEM, "rights_status": RIGHTS_STATUS,
            "fields_verified": len(FIELDS), "records_downloaded": 0,
            "city_open_data_policy": POLICY_URL,
            "date_reference": meta.get("dateFieldsTimeReference"),
            "pagination_supported": meta.get("advancedQueryCapabilities", {}).get("supportsPagination"),
            "max_record_count": meta.get("maxRecordCount"),
            "publication": False}


def metadata_probe(download=read_response, robots=check_robots):
    # Metadata and count only: no individual property records.
    robots("https://services7.arcgis.com", (LAYER, LAYER + "/query"))
    report = validate_layer(json.loads(download(LAYER, params={"f": "json"}, max_bytes=1_000_000)))
    result = json.loads(download(LAYER + "/query", params={"f": "json", "where": "1=1",
                        "returnCountOnly": "true", "returnGeometry": "false"}, max_bytes=100_000))
    count = result.get("count")
    if type(count) is not int or count < 0:
        raise ValueError("Invalid Grande Prairie count")
    report.update(status="SCHEMA_AND_COUNT_OBSERVED", total_source_rows=count)
    return report


def normalize_fixture(attributes, today, *, time_reference):
    """Offline/test mapping only. Date interpretation requires documented reference."""
    if time_reference != "UTC_INSTANT_TO_ALBERTA":
        raise ValueError("Source date time reference not confirmed")
    if set(attributes) - set(FIELDS):
        raise ValueError("Unapproved source fields")
    ident, permit = clean(attributes.get("RecordID")), clean(attributes.get("PermitNumber"))
    epoch = attributes.get("DateIssued")
    if not ident or not permit or not isinstance(epoch, (int, float)) or isinstance(epoch, bool):
        raise ValueError("Missing permit identity/date")
    day = dt.datetime.fromtimestamp(epoch / 1000, dt.timezone.utc).astimezone(ZoneInfo("America/Edmonton")).date()
    if day > today:
        raise ValueError("Future source date")
    if day < today - dt.timedelta(days=89):
        return None
    category = " | ".join(clean(attributes.get(k)) for k in
                          ("PermitType", "PermitWorkItemType", "WorkClass", "ConstructionType", "OccupancyCode"))
    if not COMMERCIAL.search(category) or RESIDENTIAL.search(category):
        return None
    return dict(source="grande_prairie_inspection_2026", city="Grande Prairie", province="AB",
                record_id=ident, permit_number=permit, date_basis="issue_date",
                source_date=day.isoformat(), category=category,
                address=clean(attributes.get("ADDRESS")),
                source_status=clean(attributes.get("PermitStatus")),
                estimated_value_cad=clean(attributes.get("VALUATION")),
                area_m2=clean(attributes.get("BuildingAreaSqMetres")),
                source_url=CATALOGUE, layer_url=LAYER, rights_status=RIGHTS_STATUS,
                procurement_state="UNVERIFIED", publication=False)


def main():
    print(json.dumps(metadata_probe(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
