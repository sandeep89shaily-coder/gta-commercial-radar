"""Windsor open-data alternative. Diagnostic only; no private fields or rows."""
import json
from gta_alberta_municipal_pilot import check_robots, read_response

HOST = "https://www.mappmycity.ca"
BASE = HOST + "/arcgis/rest/services/OpenDataServices/PlanningDevelopment/MapServer"
LICENCE = "https://opendata.citywindsor.ca/Documents/OpenDataTermsofUse.pdf"
LAYERS = {
    16: ("win_planning_vw", {"OBJECTID", "application_number", "application_description",
                            "application_type", "meeting_date", "committee_decision", "parent_folder_id"}),
    17: ("committee_of_adjustment_application", {"OBJECTID", "primary_address", "parent_folder_id",
                                                "meeting_date", "status", "zoning"}),
}

def probe(download=read_response, robots=check_robots):
    results = []
    for ident, (name, required) in LAYERS.items():
        url = BASE + "/" + str(ident)
        robots(HOST, (url, url + "/query"))
        meta = json.loads(download(url, params={"f":"json"}, max_bytes=1_000_000))
        fields = {f.get("name"):f.get("type") for f in meta.get("fields", [])}
        if meta.get("id") != ident or meta.get("name") != name or not required.issubset(fields):
            raise ValueError("Windsor source identity/schema mismatch")
        result = json.loads(download(url + "/query", params={"f":"json", "where":"1=1",
                            "returnCountOnly":"true", "returnGeometry":"false"}, max_bytes=100_000))
        count = result.get("count")
        if type(count) is not int or count < 0:
            raise ValueError("Invalid Windsor count response")
        results.append(dict(layer=ident, name=name, source_url=url, licence_url=LICENCE,
                            rows=count, required_fields_verified=len(required),
                            meeting_date_type=fields["meeting_date"],
                            date_reference=meta.get("dateFieldsTimeReference"),
                            records_downloaded=0, publication=False,
                            join_status="NOT_VERIFIED", status="SCHEMA_AND_COUNT_OBSERVED"))
    return results

if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
