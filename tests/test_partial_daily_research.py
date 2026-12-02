import unittest
from copy import deepcopy
from gta_monday_full_run import partial_collection_usable

class PartialDailyTest(unittest.TestCase):
    def test_partial_requires_current_consistent_diagnostics(self):
        d = {"discovery": {"status":"INTEGRATED_PARTIAL_REVIEW_REQUIRED",
             "collection_exit_code":1,"collector_status":"PARTIAL",
             "code_check_status":"OK_UP_TO_DATE","meeting_document_pipeline_complete":True,
             "required_stage_failures":[]},
             "integrated":{"status":"PARTIAL_REVIEW_REQUIRED","required_failed_stages":[]},
             "collector":{"status":"PARTIAL","projects":331}}
        self.assertTrue(partial_collection_usable(2,d))
        self.assertFalse(partial_collection_usable(1,d))
        for section, field, value in (
            ("discovery","collection_exit_code",2),
            ("discovery","required_stage_failures",["collector"]),
            ("discovery","code_check_status","REFUSED_OUTDATED_RELEASE"),
            ("integrated","required_failed_stages",["required"]),
            ("collector","projects",0),
            ("collector","status","OLDER_SAVED_EVIDENCE_NOT_TODAYS_RUN"),
            ("discovery","meeting_document_pipeline_complete",False)):
            with self.subTest(section=section,field=field):
                bad=deepcopy(d)
                bad[section][field]=value
                self.assertFalse(partial_collection_usable(2,bad))
        self.assertFalse(partial_collection_usable(2,{}))
