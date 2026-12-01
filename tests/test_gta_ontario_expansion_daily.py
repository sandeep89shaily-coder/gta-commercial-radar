import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import json
from gta_ontario_expansion_daily import run, GROUPS

class ExpansionTest(unittest.TestCase):
    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_no_permission_no_live_claim(self, call):
        call.return_value.stdout="{}"
        call.return_value.returncode=0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=run(root/"results",root)
            self.assertEqual(len(GROUPS),20)
            self.assertEqual(r["configured_total"],51)
            self.assertEqual(r["new_live_verified"],0)
            self.assertEqual(r["authorized_snapshot_rows"],0)
            self.assertFalse(r["publication"])
            self.assertEqual(call.call_count,4)
            self.assertTrue((root/"results"/"ONTARIO_EXPANSION_REVIEW"/"EXPANSION_STATUS.json").exists())
    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_unauthorized_snapshot_held(self,call):
        call.return_value.stdout="{}"
        call.return_value.returncode=0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            inbox=root/"ONTARIO_AUTHORIZED_INPUTS"
            inbox.mkdir()
            (inbox/"manifest.json").write_text(json.dumps([{"city":"Ottawa","snapshot":"bad.csv","authorized":False}]))
            r=run(root/"results",root)
            self.assertEqual(len(r["input_errors"]),1)
            self.assertEqual(r["authorized_snapshot_rows"],0)
