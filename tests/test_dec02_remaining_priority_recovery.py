import csv
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from gta_public_procurement import run, FIVE_DAY, COMMERCIAL_FIVE_DAY
from gta_comintel_local_ai import source_rows
from gta_lifecycle_collected_sources import scan

HEADER="referenceNumber-numeroReference,title-titre-eng,solicitationNumber-numeroSollicitation,publicationDate-datePublication,regionsOfDelivery-regionsLivraison-eng,tenderStatus-appelOffresStatut-eng,tenderClosingDate-appelOffresDateCloture"
def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

class PriorityRecoveryTests(unittest.TestCase):
    def test_general_procurement_is_review_only_and_preserves_legacy_equipment_gate(self):
        day=dt.date.today()
        closes=(day+dt.timedelta(days=14)).isoformat()
        data=(HEADER+"\n"+"\n".join(f"{ref},{title},S{ref},{day.isoformat()},Ontario,Open,{closes}" for ref,title in (
            ("A","Industrial pumps"),("B","Hamilton roof replacement"),("C","Advance procurement notice London construction management"),("D","Office stationery")))+"\n").encode()
        awards=(HEADER+",awardStatus-attributionStatut-eng,contractAwardDate-dateAttributionContrat\n").encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch("gta_public_procurement._toronto",return_value=([],day.isoformat())):
                result=run(root,today=day,download=lambda url,*a: awards if "awardNotice" in url else data)
            self.assertEqual(result["five_day_review_rows"],1)
            self.assertEqual(result["commercial_review_only_five_day_rows"],3)
            self.assertEqual(result["commercial_advance_or_information_notices"],1)
            self.assertEqual([r["record_id"] for r in read(root/FIVE_DAY)],["A"])
            commercial={r["record_id"]:r for r in read(root/COMMERCIAL_FIVE_DAY)}
            self.assertEqual(commercial["C"]["procurement_state"],"ADVANCE_OR_INFORMATION_NOTICE_NOT_OPEN_BID")
            self.assertEqual(len(source_rows(root,day)),3)
            self.assertFalse(result["publication_approved"])

    def test_lifecycle_matches_procurement_and_feddev_with_original_event_dates(self):
        day=dt.date.today()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write(name,rows):
                with (root/name).open("w",encoding="utf-8",newline="") as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0]))
                    w.writeheader();w.writerows(rows)
            write("GTA_RADAR_PUBLIC_PROCUREMENT_COMMERCIAL_INVENTORY.csv",[
                dict(title="Hitachi Energy transformer installation",scope="London plant",buyer="Utility",source_url="https://example.org/p1",source_event_date=day.isoformat(),observed_on=day.isoformat(),procurement_state="OPEN_SNAPSHOT_REQUIRES_BUYER_RECHECK"),
                dict(title="Hitachi Energy old contract",scope="London plant",buyer="Utility",source_url="https://example.org/old",source_event_date=(day-dt.timedelta(days=10)).isoformat(),observed_on=day.isoformat(),procurement_state="OPEN_SNAPSHOT_REQUIRES_BUYER_RECHECK")])
            write("GTA_RADAR_FEDDEV_ALL40_EVIDENCE.csv",[
                dict(headline="Hitachi Energy expansion",company_identified="Hitachi Energy",source_url="https://example.org/fed",article_reported_date=day.isoformat(),article_retrieval_status="FETCHED"),
                dict(headline="Hitachi Energy held",company_identified="Hitachi Energy",source_url="https://example.org/held",article_reported_date=day.isoformat(),article_retrieval_status="FAILED")])
            files,matches=scan(root,[dict(project_id="LC1",name="Hitachi Energy",search_name="Hitachi Energy",location="London")],day,0)
            self.assertEqual(sum(files.values()),2)
            self.assertEqual({m["source_url"] for m in matches["LC1"]},{"https://example.org/p1","https://example.org/fed"})
            self.assertTrue(all(m["publication"] is False for m in matches["LC1"]))
