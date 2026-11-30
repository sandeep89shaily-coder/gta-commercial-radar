"""Counts-only property identifier overlap. Not proof of an address join."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from gta_alberta_municipal_pilot import check_robots, read_response, clean
from gta_windsor_open_data_pilot import folder

HOST = "https://mappmycity.ca"
LAYER = HOST + "/arcgis/rest/services/OpenDataServices/PropertyParcels/MapServer/1"

def probe(rows, download=read_response, robots=check_robots):
    ids = {folder(r.get("property_id_candidate")) for r in rows} - {""}
    robots(HOST, (LAYER, LAYER+"/query"))
    meta = json.loads(download(LAYER, params={"f":"json"}))
    fields = {f.get("name"):f.get("type") for f in meta.get("fields", [])}
    if meta.get("id") != 1 or meta.get("name") != "AddressPolygon" or fields.get("PROP_RSN") != "esriFieldTypeInteger" or fields.get("Address") != "esriFieldTypeString":
        raise ValueError("Address polygon schema mismatch")
    matches = defaultdict(set)
    ordered = sorted(ids)
    for i in range(0,len(ordered),25):
        batch = set(ordered[i:i+25])
        query = dict(f="json",where="PROP_RSN IN ("+",".join(sorted(batch))+")",
                     outFields="PROP_RSN,Address",returnGeometry="false")
        result = json.loads(download(LAYER+"/query",params=query))
        features = result.get("features")
        if not isinstance(features,list) or result.get("exceededTransferLimit"):
            raise ValueError("Incomplete property lookup")
        for feature in features:
            a = feature.get("attributes",{})
            key = folder(a.get("PROP_RSN"))
            if key not in batch:
                raise ValueError("Unexpected property reference")
            value = clean(a.get("Address"))
            if value:
                matches[key].add(value)
    return dict(status="OVERLAP_OBSERVED_NOT_IDENTITY_CONFIRMED",commercial_candidates=len(rows),
                distinct_property_ids=len(ids), matched_property_ids=len(matches),
                unique_address_candidate_ids=sum(len(v)==1 for v in matches.values()),
                ambiguous_property_ids=sum(len(v)>1 for v in matches.values()),
                addresses_retained=0, publication=False, source_url=LAYER)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(probe(json.loads(args.input.read_text(encoding="utf-8"))),indent=2))
