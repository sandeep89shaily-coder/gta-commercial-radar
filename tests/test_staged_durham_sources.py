"""Staged Durham snapshots cannot publish false new leads or partial pages."""
import datetime as dt
from gta_staged_durham_sources import _collect,run,SELECTED
def config():
    return [{"id":name,"name":name,"enabled":False,"url":"https://maps.durham.ca/test/"+name,
             "query_url":"https://maps.durham.ca/test/"+name+"/query",
             "key_fields":["OBJECTID"],"description_fields":["DESCRIPTION"],
             "date_fields":["UPDATED"],"jurisdiction":"Durham"} for name in SELECTED]
def reader(url,params):
    if url.endswith("/query"):
        if params.get("returnCountOnly")=="true":return {"count":1}
        return {"features":[{"attributes":{"OBJECTID":1,"DESCRIPTION":"Industrial development",
                  "UPDATED":"2026-10-23"}}]}
    return {"fields":[{"name":n} for n in ("OBJECTID","DESCRIPTION","UPDATED")],
            "objectIdField":"OBJECTID"}
def test_initial_baseline_no_qualified_leads(tmp_path):
    first=run(tmp_path,today=dt.date(2026,11,3),sources=config(),fetcher=reader)
    assert first["total_rows"]==4 and first["new_or_changed_reference_records"]==0
    again=run(tmp_path,today=dt.date(2026,11,4),sources=config(),fetcher=reader)
    assert all(x["status"]=="SKIPPED_MONTHLY_CADENCE" for x in again["sources"])
def test_partial_snapshots_refused():
    c=config()[0]
    def broken(url,params):
        if url.endswith("/query"):
            if params.get("returnCountOnly")=="true":return {"count":3}
            return {"features":[]}
        return {"fields":[{"name":n} for n in ("OBJECTID","DESCRIPTION","UPDATED")],"objectIdField":"OBJECTID"}
    try:_collect(c,broken)
    except ValueError as exc:assert "EMPTY_OR_INVALID_PAGE" in str(exc)
    else:raise AssertionError("Partial source silently accepted")


def test_source_repeated_geometries_deduplicate_one_file():
    one=config()[0]
    def duplicates(url,params):
        if not url.endswith("/query"):
            return {"fields":[{"name":n} for n in ("OBJECTID","DESCRIPTION","UPDATED")],
                    "objectIdField":"OBJECTID"}
        if params.get("returnCountOnly")=="true":return {"count":2}
        return {"features":[
          {"attributes":{"OBJECTID":9,"DESCRIPTION":"Commercial facility","UPDATED":"2026-11-01"}},
          {"attributes":{"OBJECTID":9,"DESCRIPTION":"Commercial facility expansion","UPDATED":"2026-11-01"}}]}
    rows,_=_collect(one,duplicates)
    assert len(rows)==1
    assert rows[0]["project_description"]=="Commercial facility expansion"


def test_local_municipality_attribution_and_conflicting_parcels(tmp_path):
    def named(url,params):
        if not url.endswith("/query"):
            return {"fields":[{"name":n} for n in ("OBJECTID","DESCRIPTION","UPDATED","Municipality")],"objectIdField":"OBJECTID"}
        if params.get("returnCountOnly")=="true":return {"count":3}
        return {"features":[{"attributes":{"OBJECTID":i,"DESCRIPTION":"Industrial development","UPDATED":"2026-11-30","Municipality":m}} for i,m in [(1,"Clarington"),(2,"Oshawa"),(3,"")]]}
    report=run(tmp_path,today=dt.date(2026,12,1),sources=config(),fetcher=named)
    assert report["clarington_regional_reference_rows"]==2
    assert report["clarington_current_snapshot_rows"]==2
    assert report["clarington_complete_local_coverage"] is False
    again=run(tmp_path,today=dt.date(2026,12,2),sources=config(),fetcher=named)
    assert again["clarington_regional_reference_rows"]==2
    assert again["clarington_current_snapshot_rows"]==0
    def conflict(url,params):
        data=named(url,params)
        if "features" in data:
            data["features"][1]["attributes"]["OBJECTID"]=1
        return data
    rows,_=_collect(config()[0],conflict)
    row=next(r for r in rows if r["record_id"]=="1")
    assert row["local_municipality"]==""
    assert "conflicting municipality" in row["verification_required"]
