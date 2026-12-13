"""Offline readiness audit for corporate disclosure providers. No network or secrets."""
from __future__ import annotations
import argparse
import datetime as dt
import json
from pathlib import Path

REGISTRY=Path(__file__).with_name("corporate_intelligence_sources.json")
def evaluate(source, day=None):
    day=day or dt.date.today()
    result={"source_id":source["id"],"enabled":source.get("enabled") is True,
            "collection_ready":False,"public_summary_rights":False,"blockers":[]}
    if source["id"]=="SEC_EDGAR":
        result["blockers"]=["LIVE_SEC_VALIDATION_REQUIRED"]
        return result
    rights=source.get("permission") or {}
    if not result["enabled"]: result["blockers"].append("DISABLED")
    if rights.get("status")!="CONFIRMED" or not rights.get("agreement_reference"):
        result["blockers"].append("WRITTEN_PERMISSION_REQUIRED")
    until=rights.get("valid_until")
    if until:
        try:
            if dt.date.fromisoformat(until)<day:
                result["blockers"].append("PERMISSION_EXPIRED")
        except (ValueError,TypeError):
            result["blockers"].append("INVALID_PERMISSION_EXPIRY")
    if rights.get("automated_ingestion") is not True:
        result["blockers"].append("AUTOMATED_INGESTION_NOT_AUTHORIZED")
    if rights.get("internal_analysis") is not True:
        result["blockers"].append("INTERNAL_ANALYSIS_NOT_AUTHORIZED")
    retention=rights.get("retention_days")
    if type(retention) is not int or retention<1:
        result["blockers"].append("RETENTION_POLICY_REQUIRED")
    if not source.get("endpoint"): result["blockers"].append("DELIVERY_ENDPOINT_REQUIRED")
    # A configuration audit never attests that credentials, delivery, or parsing work.
    result["configuration_ready"]=not result["blockers"]
    if result["configuration_ready"]:
        result["blockers"].append("LIVE_ADAPTER_VALIDATION_REQUIRED")
    result["public_summary_rights"]=result["configuration_ready"] and rights.get("derived_facts_publication") is True
    return result

def run(registry=REGISTRY):
    data=json.loads(Path(registry).read_text(encoding="utf-8"))
    sources=data["sources"]
    ids=[s["id"] for s in sources]
    if len(ids)!=len(set(ids)): raise ValueError("Duplicate provider identifier")
    return {"publication":False,"network_access":False,"subscriptions_purchased":False,
            "sources":[evaluate(s) for s in sources]}
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry",type=Path,default=REGISTRY)
    args=parser.parse_args()
    print(json.dumps(run(args.registry),indent=2))
