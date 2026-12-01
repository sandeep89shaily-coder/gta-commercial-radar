"""County of Grande Prairie permit schema and count diagnostic; no individual rows."""
from __future__ import annotations

import json

from gta_alberta_municipal_pilot import check_robots, read_response

HOST = "https://opendataservices.countygp.ab.ca"
LAYER = HOST + "/arcgis/rest/services/Planning/MapServer/5"
LICENCE = "https://www.countygp.ab.ca/business-building-development/maps/open-data/open-data-licence/"
ATTRIBUTION = "Open Government Licence – County of Grande Prairie."
FIELDS = {"PermitNumber": "esriFieldTypeString", "Comments": "esriFieldTypeString",
          "Type": "esriFieldTypeString", "attIssueDate": "esriFieldTypeDate",
          "FULLADDRESS": "esriFieldTypeString", "MUNICIPALITY": "esriFieldTypeString",
          "ESRI_OID": "esriFieldTypeOID"}


def validate(meta):
    if meta.get("id") != 5 or meta.get("name") != "Development Permits":
        raise ValueError("County layer identity mismatch")
    actual = {f.get("name"): f.get("type") for f in meta.get("fields", [])}
    if any(actual.get(k) != v for k, v in FIELDS.items()):
        raise ValueError("County layer schema mismatch")
    return dict(layer=LAYER, licence=LICENCE, attribution=ATTRIBUTION,
                fields_verified=len(FIELDS), date_reference=meta.get("dateFieldsTimeReference"),
                pagination_supported=meta.get("advancedQueryCapabilities", {}).get("supportsPagination"),
                max_record_count=meta.get("maxRecordCount"), record_collection=False, publication=False)


def probe(download=read_response, robots=check_robots):
    robots(HOST, (LAYER, LAYER + "/query"))
    report = validate(json.loads(download(LAYER, params={"f": "json"}, max_bytes=1_000_000)))
    result = json.loads(download(LAYER + "/query", params={"f": "json", "where": "1=1",
                        "returnCountOnly": "true", "returnGeometry": "false"}, max_bytes=100_000))
    count = result.get("count")
    if type(count) is not int or count < 0:
        raise ValueError("Invalid count-only response")
    report.update(status="SCHEMA_AND_COUNT_OBSERVED", total_source_rows=count,
                  records_downloaded=0, date_basis="ISSUE_DATE_REFERENCE_REVIEW_REQUIRED")
    return report


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
