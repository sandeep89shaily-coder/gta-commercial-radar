"""Metadata-only validation for the three Ontario GIS collector sources."""
import json
from gta_ontario_ottawa_kingston_pilot import SOURCES
from gta_ontario_batch3_gis_diagnostic import probe

def main():
    results={}
    for city,s in SOURCES.items():
        try:
            meta=probe(s["url"])
            fields={f["name"]:f["type"] for f in meta["fields"]}
            required={s[k] for k in ("ident","address","category","status")}|set(s["dates"])|set(s.get("extra",()))
            if s.get("desc"):
                required.add(s["desc"])
            missing=sorted(required-fields.keys())
            result=dict(status="SCHEMA_OK" if not missing and meta["pagination"] else "SCHEMA_REVIEW",
                missing=missing,pagination=meta["pagination"],max_record_count=meta["max_record_count"],
                date_reference=meta["date_reference"],record_collection=False,rights_confirmed=False)
        except Exception as e:
            result=dict(status="ACCESS_HELD_OR_FAILED",error=str(e)[:200],record_collection=False,rights_confirmed=False)
        results[city]=result
    print(json.dumps(results,indent=2))
    return int(any(x["status"]!="SCHEMA_OK" for x in results.values()))
if __name__=="__main__":
    raise SystemExit(main())
