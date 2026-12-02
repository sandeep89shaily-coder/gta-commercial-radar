import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from gta_ontario_alternative_documents import CITIES, SOURCES, parse, run

TODAY = dt.date(2026,12,1)

class AlternativeDocumentsTests(unittest.TestCase):
    def test_target_scope(self):
        self.assertEqual(len(set(CITIES)),25)
    def test_olt_only_explicit_case_and_city(self):
        html = "<table><tr><td>OLT-26-001234</td><td>Kingston</td></tr><tr><td>Kingston</td></tr><tr><td>OLT-26-001235</td><td>Kingston and Orillia</td></tr></table>"
        rows = parse("olt",html,TODAY)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["city"],"Kingston")
        self.assertFalse(rows[0]["publication"])
    def test_archive_historical_date_and_dedup(self):
        link = '<a href="https://github.com/cityssm/council-agendas/blob/main/a.pdf">2025-12-15 - Council Agenda</a>'
        rows = parse("ssm_archive", link+link,TODAY)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["source_event_date"],"2025-12-15")
        self.assertIsNone(rows[0]["publication_date"])
    def test_civicweb_document_only(self):
        html = '<a href="/document/123">Planning agenda</a><a href="/portal/">Planning agenda</a><a href="https://evil.example/document/456">Planning agenda</a>'
        rows = parse("orillia",html,TODAY)
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["local_application_coverage"])
    def test_escribe_document_only(self):
        rows = parse("clarington",'<a href="/FileStream.ashx?DocumentId=12">Planning agenda</a>',TODAY)
        self.assertEqual(len(rows),1)
    def test_niagara_official_link_only(self):
        rows = parse("niagara",'<a href="https://www.forterie.ca/notice/123">Official notice</a><a href="https://evil.example/notice">Official notice</a>',TODAY)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["city"],"Fort Erie")
    def test_unapproved_not_fetched(self):
        with tempfile.TemporaryDirectory() as d:
            calls = []
            status = run(d,{},fetcher=lambda u: calls.append(u),today=TODAY)
            self.assertEqual(calls,[])
            self.assertEqual(status["new_full_municipal_connections"],0)
    def test_failure_preserves_reference(self):
        with tempfile.TemporaryDirectory() as d:
            approval = {"orillia":{"url":SOURCES["orillia"][2],"automated_research_allowed":True,"rights_evidence":"fixture permission"}}
            run(d,approval,fetcher=lambda u:'<a href="/document/123">Planning agenda</a>',today=TODAY)
            f = Path(d)/"orillia_LAST_NONEMPTY.json"
            before = f.read_text()
            def failed(u):
                raise PermissionError("403")
            status = run(d,approval,fetcher=failed,today=TODAY)
            self.assertEqual(f.read_text(),before)
            self.assertEqual(status["sources"]["orillia"]["current_rows"],0)
            self.assertEqual(status["sources"]["orillia"]["status"],"ACCESS_OR_PARSE_FAILED")

if __name__ == "__main__":
    unittest.main()
