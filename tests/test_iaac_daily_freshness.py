import datetime as dt,os,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from gta_iaac_live_inventory import freshness
import gta_free_source_daily as daily

class FreshnessDailyTests(unittest.TestCase):
    def test_stale_real_date_range(self):
        report=freshness({"1":[{"updated_at":"2026-09-17"},{"updated_at":"2025-01-01"}]},"2026-12-13")
        self.assertEqual(report["newest_record_age_days"],87)
        self.assertEqual(report["freshness_warning"],"SOURCE_RECORD_DATES_OLDER_THAN_30_DAYS")
        self.assertFalse(report["source_freshness_verified"])
    def test_missing_invalid_future(self):
        report=freshness({"1":[{},{"updated_at":"invalid"},{"updated_at":"2027-01-01"}]},"2026-12-13")
        self.assertEqual(report["freshness_warning"],"NO_VALID_SOURCE_DATES")
        self.assertEqual((report["missing_dates"],report["invalid_dates"],report["future_dates"]),(1,1,1))
    def test_recent_not_proof(self):
        report=freshness({"1":[{"updated_at":"2026-12-12"}]},"2026-12-13")
        self.assertEqual(report["newest_record_age_days"],1)
        self.assertFalse(report["source_freshness_verified"])
    def test_opt_in_and_daily_reuse(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{"COMINTEL_FREE_SOURCES_ENABLE":"1","COMINTEL_IAAC_LIVE_ENABLE":"1"},clear=True),patch.object(daily,"iaac_live",return_value={"status":"ALL_LAYERS_REVIEW_READY"}) as collect:
            day=dt.date(2026,12,13)
            a=daily.run_daily(folder,day=day)
            self.assertTrue(a["collection_performed_this_run"])
            self.assertFalse(a["publication"])
            self.assertTrue(daily.run_daily(folder,day=day)["reused_same_day_status"])
            collect.assert_called_once_with(Path(folder).resolve()/"FREE_CORPORATE_SOURCE_REVIEW"/"iaac_live",day="2026-12-13")
    def test_default_off(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{"COMINTEL_FREE_SOURCES_ENABLE":"1"},clear=True),patch.object(daily,"iaac_live") as collect:
            a=daily.run_daily(folder,day=dt.date(2026,12,13))
            self.assertEqual(a["sources"]["iaac_live"]["status"],"DISABLED_NOT_OPTED_IN")
            collect.assert_not_called()
if __name__=="__main__":unittest.main()
