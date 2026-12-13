import unittest
import datetime as dt
from gta_corporate_source_readiness import evaluate, run

class SourceReadinessTest(unittest.TestCase):
    def test_current_sources_not_live_ready(self):
        result=run()
        self.assertFalse(result["network_access"])
        self.assertTrue(all(not s["collection_ready"] for s in result["sources"]))
    def test_disabled_is_not_ready(self):
        result=evaluate({"id":"TMX","enabled":False})
        self.assertIn("DISABLED",result["blockers"])
        self.assertIn("WRITTEN_PERMISSION_REQUIRED",result["blockers"])
    def test_expired_permission(self):
        s={"id":"DDS","enabled":True,"endpoint":"sftp://example.invalid","permission":{"status":"CONFIRMED","agreement_reference":"synthetic test","valid_until":"2025-01-01","automated_ingestion":True,"internal_analysis":True,"retention_days":30}}
        result=evaluate(s,dt.date(2026,12,13))
        self.assertIn("PERMISSION_EXPIRED",result["blockers"])
    def test_licensed_configuration_still_requires_live_validation(self):
        s={"id":"DDS","enabled":True,"endpoint":"sftp://example.invalid","permission":{"status":"CONFIRMED","agreement_reference":"synthetic test","automated_ingestion":True,"internal_analysis":True,"retention_days":30,"derived_facts_publication":False}}
        result=evaluate(s)
        self.assertTrue(result["configuration_ready"])
        self.assertFalse(result["collection_ready"])
        self.assertFalse(result["public_summary_rights"])
        self.assertIn("LIVE_ADAPTER_VALIDATION_REQUIRED",result["blockers"])
if __name__=="__main__": unittest.main()
