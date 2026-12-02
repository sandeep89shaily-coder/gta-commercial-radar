import unittest
import tempfile
import json
from pathlib import Path
from gta_local_caption_evidence import CITIES
from gta_comintel_local_ai import run, CHAT

class MunicipalIntegrationTest(unittest.TestCase):
    def test_full_media_roster(self):
        self.assertEqual(len(CITIES),51)
        self.assertIn("Thunder Bay",CITIES)
        self.assertIn("Ottawa",CITIES)

    def test_document_only_qwen_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            calls=[]
            def fake(url,body,**kwargs):
                self.assertEqual(url,CHAT)
                calls.append(body)
                return {"model":"qwen3:8b","message":{"content":"Unverified review only"}}
            report={"document_enrichment":{"status":"REVIEW_ONLY","rows":[
                {"city":"Ottawa","source_url":"https://example.org/agenda.pdf","title":"Agenda",
                 "sha256":"a"*64,"publication":False,"excerpts":[{"page":2,"kind":"PDF_TEXT","text":"Warehouse proposal"}]}]}}
            run(root,root/"out",call=fake,expansion_report=report,radar_enabled=False)
            status=json.loads((root/"out"/"status.json").read_text())
            self.assertEqual(status["municipal_document_rows"],1)
            self.assertEqual(len(calls),1)
            self.assertFalse(status["verified_for_publication"])
