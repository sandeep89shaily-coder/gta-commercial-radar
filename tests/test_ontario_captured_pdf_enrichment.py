import tempfile
import unittest
from pathlib import Path
from gta_ontario_document_enrichment import run

class CapturedPdfEnrichmentTest(unittest.TestCase):
    def test_capture_requires_reuse_permission_and_deduplicates(self):
        url="https://www.toronto.ca/example.pdf"
        row={"city":"Toronto","url":url,"sha256":"a"*64,
             "status":"CAPTURED_SOURCE_TEXT_REVIEW_ONLY",
             "segments":[{"page":2,"excerpt":"Industrial warehouse proposal"}]}
        captured={"documents":[row,row]}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            held=run(root,{},captured=captured)
            self.assertEqual(held["rows"],[])
            self.assertEqual(held["captured_pdf_permission_held"],2)
            allowed=run(root,{},captured=captured,capture_approvals={
                url:{"internal_research_reuse_allowed":True,"rights_evidence":"synthetic fixture"}})
            self.assertEqual(allowed["captured_pdf_rows_added"],1)
            self.assertEqual(allowed["rows"][0]["excerpts"][0]["page"],2)
            self.assertFalse(allowed["rows"][0]["publication"])
