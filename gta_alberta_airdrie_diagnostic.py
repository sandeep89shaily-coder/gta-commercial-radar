"""Airdrie permit metadata and count only; no individual permit or contact records."""
import json
from gta_alberta_municipal_pilot import check_robots, read_response

HOST="https://services1.arcgis.com"
LAYER=HOST+"/bctnJobT0aahg98G/ArcGIS/rest/services/Airdrie_BuildingAndTradePermits/FeatureServer/0"
ITEM="e658674f3860493da2ee2d55ff671bff"
EXPORT="https://www.airdrie.ca/index.cfm?serviceID=2009"
LICENCE="https://data-airdrie.opendata.arcgis.com/pages/our-open-licence"
FIELDS={"OBJECTID":"esriFieldTypeOID","DateIssued":"esriFieldTypeString",
        "PermitNumber":"esriFieldTypeString","Workclass":"esriFieldTypeString",
        "ApplicationType":"esriFieldTypeString","ApplicationStatus":"esriFieldTypeString",
        "StatCanBuildingCode":"esriFieldTypeString","StatCanWorkCode":"esriFieldTypeString",
        "Description":"esriFieldTypeString","Location":"esriFieldTypeString",
        "ConstructionValue":"esriFieldTypeDouble"}

def probe(download=read_response,robots=check_robots):
    robots(HOST,(LAYER,LAYER+"/query"))
    meta=json.loads(download(LAYER,params={"f":"json"},max_bytes=2_000_000))
    if meta.get("id")!=0 or meta.get("name")!="Airdrie_BuildingAndTradePermits":
        raise ValueError("Airdrie layer identity mismatch")
    fields={f.get("name"):f.get("type") for f in meta.get("fields",[])}
    if any(fields.get(k)!=v for k,v in FIELDS.items()):
        raise ValueError("Airdrie schema mismatch")
    result=json.loads(download(LAYER+"/query",params={"f":"json","where":"1=1",
        "returnCountOnly":"true","returnGeometry":"false"},max_bytes=100_000))
    count=result.get("count")
    if type(count) is not int or count<0:
        raise ValueError("Invalid Airdrie count")
    return dict(status="SCHEMA_AND_COUNT_OBSERVED",total_source_rows=count,fields_verified=len(FIELDS),
                layer=LAYER,item_id=ITEM,licence_reference=LICENCE,manual_export=EXPORT,
                date_basis="STRING_DATE_FORMAT_REVIEW_REQUIRED",records_downloaded=0,publication=False)

if __name__=="__main__":
    print(json.dumps(probe(),indent=2))
