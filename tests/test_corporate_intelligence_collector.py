"""Offline corporate collector regression tests; no requests to SEC."""
import csv
import datetime as dt
import json
from io import BytesIO
from pypdf import PdfWriter
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import gta_corporate_intelligence_collector as c

CIK="123"
ACC="0000000123-26-000001"
BASE="https://www.sec.gov/Archives/edgar/data/123/000000012326000001/"
INDEX=BASE+ACC+"-index.htm"
PRIMARY=BASE+"primary.htm"
EXHIBIT=BASE+"release.htm"
TABLE='<table summary="Document Format Files"><tr><td>2</td><td>Release</td><td><a href="release.htm">release.htm</a></td><td>EX-99.1</td><td>100</td></tr></table>'
TODAY=dt.date.today().isoformat()
def response(url,agent,limit=25_000_000):
    if url.endswith("company_tickers.json"):
        return json.dumps({"0":{"ticker":"TEST","cik_str":123,"title":"Test Issuer"}}).encode()
    if url.endswith("CIK0000000123.json"):
        return json.dumps({"name":"Test Issuer","filings":{"recent":{"form":["6-K"],"filingDate":[TODAY],"accessionNumber":[ACC],"primaryDocument":["primary.htm"]}}}).encode()
    if url==INDEX: return TABLE.encode()
    if url==PRIMARY: return b"<p>See attached press release.</p>"
    if url==EXHIBIT: return b"<p>Procurement of equipment at Sudbury mine.</p>"
    raise AssertionError("Unexpected URL: "+url)

class CorporateCollectorTests(unittest.TestCase):
    def test_pinned_cik_fallback_and_conflict(self):
        self.assertEqual(c.resolve_issuer("FFMGF",{})["cik_str"],1641229)
        with self.assertRaises(ValueError):
            c.resolve_issuer("MINE",{"MINE":{"cik_str":123}})
        self.assertIsNone(c.resolve_issuer("UNRESOLVED",{}))
    def test_prospectus_forms(self):
        self.assertIn("424B5",c.FORMS)
        self.assertIn("F-10",c.FORMS)
    def test_incremental_and_exhibit(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(c,"download",side_effect=response) as fetch:
            root=Path(folder)
            self.assertEqual(c.run(root,"Test contact@example.com",["TEST"],14),0)
            with (root/"GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv").open(encoding="utf-8-sig") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["source_url"],EXHIBIT)
            self.assertEqual(rows[0]["document_type"],"EX-99.1")
            self.assertEqual(rows[0]["open_supplier_package_verified"],"False")
            fetch.reset_mock()
            self.assertEqual(c.run(root,"Test contact@example.com",["TEST"],14),0)
            self.assertEqual(fetch.call_count,2)
            self.assertEqual(json.loads((root/"GTA_RADAR_CORPORATE_STATUS.json").read_text())["new_candidate_signals"],0)
    def test_partial_retry(self):
        def fail(url,*args,**kwargs):
            if url==EXHIBIT: raise OSError("Temporary failure")
            return response(url,*args,**kwargs)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with patch.object(c,"download",side_effect=fail):
                self.assertEqual(c.run(root,"Test contact@example.com",["TEST"],14),1)
            ledger=json.loads((root/"GTA_RADAR_CORPORATE_LEDGER.json").read_text())
            self.assertEqual(ledger["processed_v2"],[])
            self.assertEqual(len(ledger["processed_documents"]),1)
            with patch.object(c,"download",side_effect=response) as fetch:
                self.assertEqual(c.run(root,"Test contact@example.com",["TEST"],14),0)
                self.assertNotIn(PRIMARY,[call.args[0] for call in fetch.call_args_list])
    def test_access_hold(self):
        def fail(url,*args,**kwargs):
            if url==EXHIBIT: raise c.AccessHold("SEC access restricted")
            return response(url,*args,**kwargs)
        with tempfile.TemporaryDirectory() as folder, patch.object(c,"download",side_effect=fail):
            root=Path(folder)
            self.assertEqual(c.run(root,"Test contact@example.com",["TEST"],14),1)
            self.assertEqual(json.loads((root/"GTA_RADAR_CORPORATE_STATUS.json").read_text())["status"],"ACCESS_HOLD")
    def test_index_unsafe_link(self):
        html=TABLE.replace("release.htm","https://example.org/ex.htm")
        docs,skipped=c.exhibit_documents(html,INDEX)
        self.assertEqual(docs,[])
        self.assertEqual(len(skipped),1)
    def test_keyword_false_positive(self):
        self.assertFalse(list(c.extract("<p>Ontario address</p><p>Expansion of factory in Texas.</p>")))
    def test_pdf_exhibit_link(self):
        docs,skipped=c.exhibit_documents(TABLE.replace("release.htm","release.pdf"),INDEX)
        self.assertEqual(docs,[("EX-99.1",BASE+"release.pdf")])
        self.assertEqual(skipped,[])
    def test_unsupported_image(self):
        docs,skipped=c.exhibit_documents(TABLE.replace("release.htm","release.png"),INDEX)
        self.assertEqual(docs,[])
        self.assertEqual(skipped[0]["reason"],"unsupported format or nonlocal exhibit")
    def test_blank_pdf_manual_review(self):
        writer=PdfWriter()
        writer.add_blank_page(width=612,height=792)
        stream=BytesIO()
        writer.write(stream)
        rows,gaps=c.document_signals(stream.getvalue(),BASE+"release.pdf")
        self.assertEqual(rows,[])
        self.assertEqual(gaps[0]["page"],1)
        self.assertIn("no extractable text",gaps[0]["reason"])
    def test_pdf_page_evidence(self):
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        writer=PdfWriter()
        page=writer.add_blank_page(width=612,height=792)
        font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
        page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
        contents=DecodedStreamObject()
        contents.set_data(b"BT /F1 12 Tf 50 700 Td (Procurement of equipment at Sudbury mine.) Tj ET")
        page[NameObject("/Contents")]=writer._add_object(contents)
        stream=BytesIO()
        writer.write(stream)
        rows,gaps=c.document_signals(stream.getvalue(),BASE+"release.pdf")
        self.assertFalse(gaps)
        self.assertEqual(rows[0][0],1)
        self.assertEqual(rows[0][2],"procurement")
        def pdf_response(url,*args,**kwargs):
            if url==INDEX: return TABLE.replace("release.htm","release.pdf").encode()
            if url==BASE+"release.pdf": return stream.getvalue()
            return response(url,*args,**kwargs)
        with tempfile.TemporaryDirectory() as folder, patch.object(c,"download",side_effect=pdf_response):
            root=Path(folder)
            self.assertEqual(c.run(root,"Test contact@example.com",["TEST"],14),0)
            with (root/"GTA_RADAR_CORPORATE_REVIEW_QUEUE.csv").open(encoding="utf-8-sig") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(rows[0]["pdf_page_number"],"1")
            self.assertEqual(rows[0]["source_url"],BASE+"release.pdf")
if __name__=="__main__": unittest.main()
