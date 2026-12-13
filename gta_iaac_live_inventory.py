"""Official IAAC assessment inventory collector; complete layer snapshots or hold."""
from __future__ import annotations
import argparse,datetime as dt,json,re,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
ROOT=Path(__file__).resolve().parent
BASE="https://maps-cartes.services.geo.ca/server_serveur/rest/services/IAAC/assessment_inventory_en/MapServer"
LAYERS={0:"Completed",1:"In progress",2:"Terminated"}
REQUIRED={"project_id","project_name_en","province_codes","project_state_en"}
OPTIONAL={"project_cat_en","proponent_en","location_en","responsible_authority_en","project_url_en","start_date","location_type_en","coordinates","latitude","longitude","updated_at","description_en"}
CATALOGUE="https://open.canada.ca/data/en/dataset/f4c51eaa-a6ca-48b9-a1fc-b0651da20509"
def allowed(url):
    p=urlsplit(url)
    return (p.scheme=="https" and p.hostname=="maps-cartes.services.geo.ca" and p.port in {None,443}
            and not p.username and not p.password and
            re.fullmatch(re.escape(urlsplit(BASE).path)+r"(?:/[012](?:/query)?)?",p.path))
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError("Unapproved redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def request(url,params):
    if not allowed(url):raise ValueError("Unapproved IAAC endpoint")
    time.sleep(0.3)
    with build_opener(Redirect()).open(Request(url+"?"+urlencode(dict(params,f="json")),headers={"User-Agent":"ComIntel-OpenData-Review/1.0","Accept":"application/json","Accept-Encoding":"identity"}),timeout=40) as response:
        if not allowed(response.geturl()):raise ValueError("Unexpected final endpoint")
        data=response.read(8_000_001)
        if len(data)>8_000_000:raise ValueError("Response size bound")
    return json.loads(data)
def checked(obj):
    if not isinstance(obj,dict) or "error" in obj:raise ValueError("ArcGIS error response")
    return obj
def collect_layer(layer,fetch):
    url=BASE+"/"+str(layer)
    meta=checked(fetch(url,{}))
    if meta.get("name")!=LAYERS[layer]:raise ValueError("Unexpected layer name")
    fields={x["name"]:x["type"] for x in meta["fields"]}
    if not REQUIRED<=fields.keys():raise ValueError("Unverified IAAC field schema; missing: "+", ".join(sorted(REQUIRED-fields.keys())))
    oid=[k for k,v in fields.items() if v=="esriFieldTypeOID"]
    if len(oid)!=1 or (meta.get("uniqueIdInfo") or {}).get("OIDFieldContainsHashValue"):raise ValueError("Unsupported object identifier")
    oid=oid[0]
    selected=sorted((REQUIRED|OPTIONAL)&fields.keys()|{oid})
    q=url+"/query"
    ids=checked(fetch(q,{"where":"1=1","returnIdsOnly":"true"})).get("objectIds")
    if not isinstance(ids,list) or any(type(i)!=int for i in ids) or len(ids)!=len(set(ids)):raise ValueError("Invalid object ID inventory")
    before=checked(fetch(q,{"where":"1=1","returnCountOnly":"true"})).get("count")
    if before!=len(ids):raise ValueError("Object ID count mismatch")
    rows=[]
    batch=min(100,int(meta.get("maxRecordCount") or 100))
    if batch<1:raise ValueError("Invalid service record limit")
    for start in range(0,len(ids),batch):
        subset=ids[start:start+batch]
        result=checked(fetch(q,{"objectIds":",".join(map(str,subset)),"outFields":",".join(selected),"returnGeometry":"false"}))
        if result.get("exceededTransferLimit"):raise ValueError("Truncated feature response")
        attrs=[x["attributes"] for x in result["features"]]
        if len(attrs)!=len(subset) or {r.get(oid) for r in attrs}!=set(subset):raise ValueError("Incomplete feature batch")
        for r in attrs:
            if not REQUIRED<=r.keys():raise ValueError("Missing project attribute")
            if not re.search(r"\b(?:Ontario|ON)\b",str(r.get("province_codes") or ""),re.I):continue
            pid=str(r["project_id"] or "").strip()
            if not pid or len(pid)>16 or not str(r["project_name_en"] or "").strip():raise ValueError("Invalid Ontario project identity")
            # Preserve official URL verbatim; do not assume all registry IDs are numeric.
            source_url=str(r.get("project_url_en") or "").strip()
            parsed=urlsplit(source_url)
            trusted=parsed.scheme=="https" and parsed.hostname in {"iaac-aeic.gc.ca","www.iaac-aeic.gc.ca","ceaa-acee.gc.ca","www.ceaa-acee.gc.ca"} and not parsed.username and not parsed.password and parsed.port in {None,443}
            registry_url=source_url if trusted else ("https://iaac-aeic.gc.ca/050/evaluations/proj/"+pid if re.fullmatch(r"\d+",pid) else None)
            rows.append(dict({k:r.get(k) for k in selected if k!=oid},project_id=pid,layer=layer,layer_name=LAYERS[layer],registry_url=registry_url))
    after=checked(fetch(q,{"where":"1=1","returnIdsOnly":"true"})).get("objectIds")
    if not isinstance(after,list) or len(after)!=len(ids) or set(after)!=set(ids):raise ValueError("Inventory changed during retrieval")
    return rows,{"status":"ALL_ENUMERATED_IDS_FETCHED","enumerated_records":len(ids),"ontario_records":len(rows),"fields":selected}
def save(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8");tmp.replace(path)
def freshness(grouped,day):
    # Record timestamps describe source records, not feed publication or
    # actual project milestones. Threshold is an operational review warning.
    observed=dt.date.fromisoformat(str(day))
    valid=[];missing=0;invalid=0;future=0
    for rows in grouped.values():
        for row in rows:
            value=row.get("updated_at")
            if not value:
                missing+=1;continue
            try:stamp=dt.date.fromisoformat(str(value))
            except ValueError:
                invalid+=1;continue
            if stamp>observed:
                future+=1;continue
            valid.append(stamp)
    newest=max(valid,default=None)
    age=(observed-newest).days if newest else None
    return {"newest_source_record_update":str(newest) if newest else None,
            "newest_record_age_days":age,"staleness_warning_days":30,
            "dated_records":len(valid),"missing_dates":missing,"invalid_dates":invalid,"future_dates":future,
            "freshness_warning":"NO_VALID_SOURCE_DATES" if age is None else ("SOURCE_RECORD_DATES_OLDER_THAN_30_DAYS" if age>30 else "RECENT_RECORD_DATE_PRESENT_NOT_FEED_FRESHNESS_PROOF"),
            "source_freshness_verified":False}
def run(results,*,fetch=request,day=None):
    root=Path(results).resolve()
    if root.is_relative_to(ROOT/"website"):raise ValueError("Private review only")
    root.mkdir(parents=True,exist_ok=True)
    day=day or dt.date.today().isoformat()
    status={"source_url":CATALOGUE,"observed":day,"layers":{},"publication":False,"verified_open_supplier_packages":0}
    grouped={}
    for layer in LAYERS:
        try:
            def observed_fetch(url,params):
                obj=fetch(url,params)
                if not params and url==BASE+"/"+str(layer):
                    save(root/("IAAC_LAYER_"+str(layer)+"_METADATA.json"),obj)
                return obj
            rows,info=collect_layer(layer,observed_fetch)
            status["layers"][str(layer)]=info
            for r in rows:
                grouped.setdefault(str(r["project_id"]),[]).append(r)
        except Exception as exc:
            status["layers"][str(layer)]={"status":"HELD","error_type":type(exc).__name__,"error_message":str(exc)[:1000]}
    out=root/"GTA_RADAR_IAAC_LIVE_STATUS.json"
    if any(v["status"]!="ALL_ENUMERATED_IDS_FETCHED" for v in status["layers"].values()) or not grouped:
        status.update(status="PARTIAL_OR_EMPTY_SNAPSHOT_HELD",baseline_replaced=False)
        save(out,status);return status
    # A project may have multiple mapped locations. Preserve distinct rows,
    # including conflicting status/layer information, rather than guessing.
    records={k:sorted({json.dumps(v,sort_keys=True,ensure_ascii=False) for v in values}) for k,values in grouped.items()}
    ledger=root/"GTA_RADAR_IAAC_LIVE_BASELINE.json"
    prior=json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else {}
    old=prior.get("records",{})
    changes=[{"project_id":k,"observation":"FIRST_OBSERVED" if k not in old else "SOURCE_RECORDS_CHANGED","records":[json.loads(v) for v in values],"project_event_date_verified":False,"publication":False} for k,values in records.items() if old.get(k)!=values]
    save(root/"GTA_RADAR_IAAC_LIVE_CHANGES.json",{"observed":day,"changes":changes,"missing_ids_review_only":sorted(set(old)-set(records)),"publication":False})
    save(ledger,{"observed":day,"records":dict(old,**records)})
    status.update(status="ALL_LAYERS_REVIEW_READY",baseline_replaced=True,unique_ontario_project_ids=len(records),changed_project_ids=len(changes),first_observed_project_ids=sum(c["observation"]=="FIRST_OBSERVED" for c in changes),previously_observed_changed_ids=sum(c["observation"]=="SOURCE_RECORDS_CHANGED" for c in changes),**freshness(grouped,day))
    save(out,status);return status
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results",type=Path,required=True)
    print(json.dumps(run(parser.parse_args().results),indent=2))
