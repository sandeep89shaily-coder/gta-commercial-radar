"""Federal CanadaBuys western delivery-region research; not complete provincial procurement."""
import argparse
import json
from pathlib import Path
from gta_public_procurement import run, _download
from gta_alberta_municipal_pilot import check_robots

PROVINCES=("Alberta","British Columbia","Saskatchewan","Manitoba")
HOST="https://canadabuys.canada.ca"
LICENCE="https://open.canada.ca/en/open-government-licence-canada"
TENDERS="https://open.canada.ca/data/en/dataset/6abd20d4-7a1c-4b38-baa2-9525d0bb2fd2"
AWARDS="https://open.canada.ca/data/en/dataset/a1acb126-9ce8-40a9-b889-5da2b1dd20cb"

def permitted_download(url,limit=64_000_000):
    if not url.startswith(HOST+"/opendata/pub/"):
        raise ValueError("Unexpected western procurement endpoint")
    check_robots(HOST,(url,))
    return _download(url,limit)

def pilot(root, *, today=None, download=permitted_download):
    # Fixed child directory avoids accidental collisions with Ontario state files.
    target=Path(root)/"WESTERN_FEDERAL_PROCUREMENT"
    result=run(target,today=today,download=download,provinces=PROVINCES,include_toronto=False)
    result.update(scope="FEDERAL_CANADABUYS_DELIVERY_REGIONS_ONLY",provinces=list(PROVINCES),
                  licence_url=LICENCE,tenders_catalogue=TENDERS,awards_catalogue=AWARDS,
                  verified_buyer_ready=0,publication_approved=False)
    (target/"WESTERN_PROCUREMENT_STATUS.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    result=pilot(p.parse_args().output)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["status"]=="COLLECTED" else 1)
