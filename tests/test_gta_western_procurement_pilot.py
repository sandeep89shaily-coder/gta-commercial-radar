import tempfile
import unittest
from pathlib import Path
from gta_public_procurement import _canada
from gta_western_procurement_pilot import PROVINCES, pilot

HEADER="referenceNumber-numeroReference,title-titre-eng,solicitationNumber-numeroSollicitation,publicationDate-datePublication,regionsOfDelivery-regionsLivraison-eng,tenderStatus-appelOffresStatut-eng,tenderClosingDate-appelOffresDateCloture"
CSV=(HEADER+"\nA,Industrial pumps,S1,2026-11-27,Alberta,Open,2026-12-15\nB,Industrial pumps,S2,2026-11-27,Ontario,Open,2026-12-15\nC,Industrial pumps,S3,2026-11-27,British Columbia,Open,2026-12-15\n").encode()

class WesternProcurementTests(unittest.TestCase):
    def test_region_filter(self):
        download=lambda *args: CSV
        self.assertEqual([r["record_id"] for r in _canada("new.csv",download)[0]],["B"])
        self.assertEqual([r["record_id"] for r in _canada("new.csv",download,provinces=PROVINCES)[0]],["A","C"])
    def test_isolated_output_and_partial_award_failure(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as root:
            summary=pilot(root,today=dt.date(2026,11,30),download=lambda *args:CSV)
            self.assertEqual(summary["open_snapshot_rows"],2)
            self.assertEqual(summary["verified_buyer_ready"],0)
            self.assertFalse(summary["publication_approved"])
            self.assertNotIn("TORONTO_OPEN",summary["sources"])
            self.assertTrue((Path(root)/"WESTERN_FEDERAL_PROCUREMENT"/"WESTERN_PROCUREMENT_STATUS.json").is_file())
            self.assertFalse((Path(root)/"GTA_RADAR_PUBLIC_PROCUREMENT.csv").exists())

    def test_ontario_default_run_compatibility(self):
        import datetime as dt
        from unittest.mock import patch
        from gta_public_procurement import run
        awards=(HEADER+",awardStatus-attributionStatut-eng,contractAwardDate-dateAttributionContrat\n").encode()
        def download(url,*args):
            return awards if "awardNotice" in url else CSV
        with tempfile.TemporaryDirectory() as root:
            with patch("gta_public_procurement._toronto",return_value=([],"2026-11-30")) as toronto:
                result=run(root,today=dt.date(2026,11,30),download=download)
            self.assertEqual(toronto.call_count,2)
            self.assertEqual(result["status"],"COLLECTED")
            self.assertEqual(result["open_snapshot_rows"],1)
            self.assertEqual(result["five_day_review_rows"],1)
            self.assertIn("TORONTO_OPEN",result["sources"])
            import csv
            with (Path(root)/"GTA_RADAR_PUBLIC_PROCUREMENT.csv").open(encoding="utf-8-sig") as f:
                records=list(csv.DictReader(f))
            self.assertEqual([r["record_id"] for r in records],["B"])
            self.assertEqual(records[0]["city"],"Ontario (site unverified)")
