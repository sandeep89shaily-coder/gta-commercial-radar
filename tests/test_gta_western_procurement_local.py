import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from gta_western_procurement_local import attest_downloads, local_import, filenames
from test_gta_western_procurement_pilot import HEADER, CSV

class WesternLocalTests(unittest.TestCase):
    def test_local_only_and_checksum(self):
        today=dt.date(2026,11,30)
        with tempfile.TemporaryDirectory() as root:
            source=Path(root)/"source"
            source.mkdir()
            output=Path(root)/"output"
            awards=(HEADER+",awardStatus-attributionStatut-eng,contractAwardDate-dateAttributionContrat\n").encode()
            for name in filenames(today):
                (source/name).write_bytes(awards if "awardNotice" in name else CSV)
            attest_downloads(source,today)
            with patch("requests.get",side_effect=AssertionError("unexpected network")):
                result=local_import(source,output,today)
                self.assertEqual(result["status"],"COLLECTED")
                self.assertEqual(result["open_snapshot_rows"],2)
                self.assertEqual(result["access_mode"],"LOCAL_OPERATOR_SUPPLIED_NO_NETWORK")
                self.assertFalse(result["publication_approved"])
                (source/filenames(today)[0]).write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                    local_import(source,output,today)
