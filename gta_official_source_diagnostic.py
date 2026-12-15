"""Bounded official-source endpoint diagnostics, no publication or bulk downloads."""
from __future__ import annotations
import argparse,csv,io,json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
ROOT=Path(__file__).resolve().parent
SOURCES={
    "HICC_CSV":("https://www.infrastructure.gc.ca/alt-format/opendata/project-list-liste-de-projets-bil.csv","csv"),
    "HICC_FORECAST_CSV":("https://www.infrastructure.gc.ca/alt-format/opendata/project-list-with-forcast-dates-liste-de-projets-avec-dates-prevu-en.csv","csv"),
    "HICC_DICTIONARY":("https://www.infrastructure.gc.ca/alt-format/opendata/project-list-dictionary-liste-de-projets-dictionnaire-en.txt","text"),
    "IAAC_SERVICE":("https://maps-cartes.services.geo.ca/server_serveur/rest/services/IAAC/assessment_inventory_en/MapServer?f=pjson","arcgis"),
}
HOSTS={"www.infrastructure.gc.ca","infrastructure.gc.ca","housing-infrastructure.canada.ca","maps-cartes.services.geo.ca"}
MAX=512_000
def allowed(url):
    p=urlsplit(url)
    return p.scheme=="https" and p.hostname in HOSTS and p.port in {None,443} and not p.username and not p.password
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError("Unapproved host")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,kind):
    if not allowed(url):raise ValueError("Unapproved host")
    headers={"User-Agent":"ComIntel-OpenData-Review/1.0","Accept-Encoding":"identity"}
    if kind=="csv":headers["Range"]="bytes=0-65535"
    with build_opener(Redirect()).open(Request(url,headers=headers),timeout=30) as response:
        if not allowed(response.geturl()):raise ValueError("Unapproved final host")
        if response.headers.get("Content-Encoding","identity").lower()!="identity":raise ValueError("Unexpected encoding")
        data=response.read(MAX+1)
        return data[:MAX],len(data)>MAX,response.geturl()
def inspect(data,kind,truncated=False):
    text=data.decode("utf-8-sig")
    if text.lstrip().startswith("<"):raise ValueError("HTML instead of data")
    if kind=="csv":
        if "\n" not in text:raise ValueError("Incomplete CSV header")
        columns=next(csv.reader(io.StringIO(text)))
        if len(columns)<3 or len(set(columns))!=len(columns):raise ValueError("Unrecognized CSV header")
        return {"status":"HEADER_OBSERVED","columns":columns}
    if truncated:raise ValueError("Metadata exceeds diagnostic bound")
    if kind=="arcgis":
        obj=json.loads(text)
        if "error" in obj or not isinstance(obj.get("layers"),list):raise ValueError("Unrecognized ArcGIS service")
        return {"status":"SERVICE_METADATA_OBSERVED","layers":[{"id":v["id"],"name":v["name"]} for v in obj["layers"]],"max_record_count":obj.get("maxRecordCount")}
    if not text.strip():raise ValueError("Empty dictionary")
    return {"status":"DICTIONARY_OBSERVED","dictionary_text":text}
def run(output,fetcher=fetch,*,source_names=None):
    out=Path(output).resolve()
    if out.is_relative_to(ROOT/"website"):raise ValueError("Private diagnostic only")
    rows={}
    selected = SOURCES if source_names is None else {name: SOURCES[name] for name in source_names}
    for name,(url,kind) in selected.items():
        try:
            data,truncated,final=fetcher(url,kind)
            rows[name]={"url":url,"final_url":final,**inspect(data,kind,truncated)}
        except Exception as exc:rows[name]={"url":url,"status":"HELD","error_type":type(exc).__name__}
    result={"sources":rows,"full_data_downloaded":False,"live_collection_verified":False,"publication":False}
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix(".tmp")
    temp.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    temp.replace(out)
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(run(a.output),indent=2))
