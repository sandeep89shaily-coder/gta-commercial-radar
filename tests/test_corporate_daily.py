import csv
import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import gta_corporate_daily as d

class CorporateDailyTests(unittest.TestCase):
    def test_disabled(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"COMINTEL_CORPORATE_ENABLE":"0"}):
            self.assertEqual(d.run_daily(folder)["status"],"DISABLED_PENDING_LIVE_VALIDATION")
            self.assertFalse((Path(folder)/"CORPORATE_INTELLIGENCE_REVIEW").exists())
    def test_missing_contact(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"COMINTEL_CORPORATE_ENABLE":"1","SEC_USER_AGENT":""}):
            self.assertEqual(d.run_daily(folder)["status"],"HELD_MISSING_SEC_CONTACT")
    def test_full_watchlist_every_day_and_same_day_reuse(self):
        with (d.ROOT/"corporate_intelligence_watchlist.csv").open(encoding="utf-8-sig",newline="") as f:
            expected=list(dict.fromkeys(row["ticker"].strip().upper() for row in csv.DictReader(f)))
        self.assertGreater(len(expected),50)
        def fake_collect(root,agent,batch,days):
            self.assertEqual(batch,expected)
            self.assertEqual(days,30)
            d.save_json(root/"GTA_RADAR_CORPORATE_STATUS.json",{"status":"PASSED","new_candidate_signals":1})
            (root/"GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv").write_text("signal_id,cik,accession,source_url,evidence_excerpt\n",encoding="utf-8")
            return 0
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"COMINTEL_CORPORATE_ENABLE":"1","SEC_USER_AGENT":"Mock test@example.com"}),patch.object(d,"collect",side_effect=fake_collect) as collect,patch.object(d,"match",return_value={"existing_project_review_count":1}):
            day=dt.date(2026,12,13)
            a=d.run_daily(folder,day=day)
            b=d.run_daily(folder,day=day)
            c=d.run_daily(folder,day=day+dt.timedelta(days=1))
            self.assertEqual(a["status"],"REVIEW_READY")
            self.assertEqual(a["consolidated_review"]["raw_signal_count"],0)
            self.assertTrue(b["reused_same_day_status"])
            self.assertFalse(b["collection_performed_this_run"])
            self.assertEqual(a["coverage_mode"],"FULL_WATCHLIST_DAILY")
            self.assertEqual(a["requested_tickers"],len(expected))
            self.assertEqual(c["requested_tickers"],len(expected))
            self.assertTrue(c["full_scan_completed"])
            self.assertEqual(collect.call_count,2)
    def test_access_hold_no_match(self):
        def fake_collect(root,agent,batch,days):
            d.save_json(root/"GTA_RADAR_CORPORATE_STATUS.json",{"status":"ACCESS_HOLD"})
            return 1
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"COMINTEL_CORPORATE_ENABLE":"1","SEC_USER_AGENT":"Mock test@example.com"}),patch.object(d,"collect",side_effect=fake_collect),patch.object(d,"match") as match:
            self.assertEqual(d.run_daily(folder,day=dt.date(2026,12,13))["status"],"COLLECTION_HELD")
            match.assert_not_called()
if __name__=="__main__": unittest.main()
