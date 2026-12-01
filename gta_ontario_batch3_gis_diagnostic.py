"""Metadata-only municipal GIS diagnostic; no project records retrieved."""
import json
from urllib.parse import urlsplit
from gta_alberta_municipal_pilot import check_robots, read_response

SOURCES={
 "Thunder Bay":"https://services5.arcgis.com/h9xShea49ZANgOtx/arcgis/rest/services/Building_Permits/FeatureServer",
 "Belleville":"https://gis.belleville.ca/arcgis/rest/services/BV_GIS/Development_Applications/MapServer/0",
}
def probe(url, download=read_response, robots=check_robots):
    origin="https://"+urlsplit(url).netloc
    robots(origin,(url,))
    data=json.loads(download(url,params={"f":"json"}))
    if "error" in data:
        raise ValueError("ArcGIS metadata error")
    return {"name":data.get("name"),"layers":[{"id":x.get("id"),"name":x.get("name")} for x in data.get("layers",[])],
            "fields":[{"name":x.get("name"),"type":x.get("type")} for x in data.get("fields",[])],
            "pagination":data.get("advancedQueryCapabilities",{}).get("supportsPagination"),
            "max_record_count":data.get("maxRecordCount"),"date_reference":data.get("dateFieldsTimeReference"),
            "record_collection":False}
def main():
    result={}
    for city,url in SOURCES.items():
        try:
            result[city]=dict(status="METADATA_OK",**probe(url))
        except Exception as e:
            result[city]=dict(status="HELD_OR_FAILED",error=str(e)[:200])
    print(json.dumps(result,indent=2))
    return int(any(x["status"]!="METADATA_OK" for x in result.values()))
if __name__=="__main__":
    raise SystemExit(main())
