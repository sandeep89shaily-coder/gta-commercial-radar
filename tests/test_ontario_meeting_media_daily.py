import json
import tempfile
import unittest
from pathlib import Path
from gta_ontario_meeting_media_daily import run

class MeetingMediaTest(unittest.TestCase):
    def test_empty_is_not_live(self):
        with tempfile.TemporaryDirectory() as t:
            r=run(Path(t)/"inputs",Path(t)/"out")
            self.assertEqual(r["configured_municipalities"],51)
            self.assertFalse(r["publication"])
            self.assertEqual(r["rows"],[])
    def test_authorized_caption_for_new_city(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"meeting.vtt").write_text("WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nIndustrial warehouse development\n",encoding="utf-8")
            (p/"municipal_meeting_media.json").write_text(json.dumps([{
              "city":"Thunder Bay","recording_url":"https://example.org/meeting",
              "kind":"caption","file":"meeting.vtt","internal_research_reuse_allowed":True,
              "rights_evidence":"Synthetic fixture only"}]),encoding="utf-8")
            r=run(p,p/"out")
            self.assertEqual(r["inputs"][0]["status"],"MEDIA_REVIEW_ONLY")
            self.assertFalse(r["publication"])
            r=run(p,p/"out")
            self.assertEqual(r["inputs"][0]["status"],"UNCHANGED_MEDIA_REVIEW_REUSED")
