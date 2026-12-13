import datetime as dt,json,tempfile,unittest
from pathlib import Path
import gta_federal_commercial_news as n
class FederalNewsTests(unittest.TestCase):
    def test_geography_and_date(self):
        day=dt.date(2026,12,13)
        e={"url":"https://www.canada.ca/en/example/project.html","title":"Industrial plant expansion","body":"Funding awarded","publisher_date":"2026-12-12"}
        self.assertIsNone(n.signal(e,"ISED",day,30))
        self.assertIsNotNone(n.signal(e,"FEDNOR",day,30))
        self.assertIsNotNone(n.signal(dict(e,body="Funding awarded in Sudbury"),"ISED",day,30))
        self.assertIsNone(n.signal(dict(e,publisher_date="2026-12-14"),"FEDNOR",day,30))
        self.assertIsNone(n.signal(dict(e,url="https://example.org/x"),"FEDNOR",day,30))
    def test_duplicate_and_failure_retains_ledger(self):
        day=dt.date(2026,12,13)
        atom=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Sudbury mine expansion funding</title><published>2026-12-12T12:00:00Z</published><link href="https://www.canada.ca/en/example/project.html"/><summary>Mining equipment investment</summary></entry></feed>'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            config=root/"feeds.json"
            config.write_text(json.dumps({"feeds":[{"id":"FEDNOR","endpoint":"a"},{"id":"ISED","endpoint":"b"}]}))
            result=n.run(root,today=day,fetcher=lambda _:atom,config=config)
            self.assertEqual(result["candidates_this_run"],1)
            ledger=root/"GTA_RADAR_FEDERAL_NEWS_LEDGER.json"
            before=ledger.read_bytes()
            row=next(iter(json.loads(before).values()))
            self.assertEqual(row["source_ids"],["FEDNOR","ISED"])
            def fail(_):raise OSError("offline")
            result=n.run(root,today=day,fetcher=fail,config=config)
            self.assertEqual(result["status"],"NO_FEEDS_PARSED")
            self.assertEqual(ledger.read_bytes(),before)
if __name__=="__main__":unittest.main()
