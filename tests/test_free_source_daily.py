import datetime as dt,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import gta_free_source_daily as f
class FreeSourceDailyTests(unittest.TestCase):
    def test_default_disabled(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{},clear=True):
            self.assertEqual(f.run_daily(folder)["status"],"DISABLED_PENDING_LIVE_VALIDATION")
            self.assertFalse((Path(folder)/"FREE_CORPORATE_SOURCE_REVIEW").exists())
    def test_opt_in_once_per_day_and_no_implicit_network(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{"COMINTEL_FREE_SOURCES_ENABLE":"1"},clear=True),patch.object(f,"news") as news:
            day=dt.date(2026,12,13)
            a=f.run_daily(folder,day=day)
            self.assertEqual(a["sources"]["federal_grants"]["status"],"LOCAL_INPUT_NOT_CONFIGURED")
            self.assertFalse(a["collection_performed_this_run"])
            self.assertFalse(a["publication"])
            b=f.run_daily(folder,day=day)
            self.assertTrue(b["reused_same_day_status"])
            news.assert_not_called()
    def test_source_failure_isolated(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{"COMINTEL_FREE_SOURCES_ENABLE":"1","COMINTEL_FEDERAL_NEWS_ENABLE":"1"},clear=True),patch.object(f,"news",side_effect=OSError("offline")):
            a=f.run_daily(folder,day=dt.date(2026,12,13))
            self.assertEqual(a["sources"]["federal_news"]["status"],"HELD")
            self.assertEqual(a["sources"]["licensed_feed_readiness"]["status"],"CONFIGURATION_AUDITED_NO_LIVE_ACCESS")
            self.assertFalse(a["lifecycle_updates_applied"])
    def test_local_grants_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            csv=root/"grants.csv";csv.write_text("synthetic")
            with patch.dict(os.environ,{"COMINTEL_FREE_SOURCES_ENABLE":"1","COMINTEL_GRANTS_CSV":str(csv)},clear=True),patch.object(f,"grants",return_value={"status":"REVIEW_READY"}) as grants:
                a=f.run_daily(root,day=dt.date(2026,12,13))
                self.assertEqual(a["sources"]["federal_grants"]["status"],"REVIEW_READY")
                grants.assert_called_once()
                self.assertFalse(a["local_snapshot_freshness_verified"])
if __name__=="__main__":unittest.main()
