import datetime as dt
import unittest
from gta_ontario_seven_notice_pilot import parse,SOURCES

class NoticeTests(unittest.TestCase):
    def test_each_city(self):
        examples={
          "Cornwall":"Notice of public meeting zoning Z-05-26",
          "St. Thomas":"Planning application plan of subdivision 34T 26503",
          "Stratford":"Official plan amendment OPA2-26 and zoning Z08-26",
          "Sault Ste. Marie":"Zoning amendment A-6-26-Z",
          "Welland":"Notice concerning proposed planning applications",
          "Leamington":"Zoning by-law amendment ZBA #381",
          "Quinte West":"Notice of public meeting zoning amendment D09-S35-25",
        }
        for city,heading in examples.items():
            with self.subTest(city=city):
                host,prefix,_=SOURCES[city]
                url="https://"+host+prefix+("example/" if prefix.endswith("/") else "")
                row=parse(city,url,heading+"\nPosted: November 25, 2026\nMeeting December 8, 2026",dt.date(2026,11,30))
                self.assertIsNotNone(row)
                self.assertEqual(row["source_notice_date"],"2026-11-25")
                self.assertEqual(row["source_publication_date"],"")
                self.assertFalse(row["publication"])
    def test_withdrawal_and_date(self):
        url="https://www.stratford.ca/live-here/building-and-planning-services/planning"
        row=parse("Stratford",url,"Zoning Z08-26\nApplications withdrawn",dt.date(2026,11,30))
        self.assertEqual(row["record_state"],"HOLD_CLOSURE_REVIEW")
        self.assertEqual(row["source_notice_date"],"")
        with self.assertRaises(ValueError):
            parse("Stratford",url,"Zoning Z08-26\nPosted: December 1, 2026",dt.date(2026,11,30))
    def test_observed_notice_formats(self):
        today=dt.date(2026,12,1)
        cornwall="https://www.cornwall.ca/en/news/posts/notice-of-the-passing-of-by-law-2026-103-1700-mcconnell-avenue/"
        row=parse("Cornwall",cornwall,"NOTICE OF THE PASSING OF BY-LAW 2026-103 - 1700 McConnell Avenue\nNov 19, 2026\nTAKE NOTICE THAT Council passed Zoning By-law Amendment.",today)
        self.assertEqual(row["source_notice_date"],"2026-11-19")
        self.assertEqual(row["source_publication_date"],"")
        st="https://www.stthomas.ca/business-development/planning-and-development/current-planning-applications/"
        row=parse("St. Thomas",st,"Proposed Zoning By-law Amendment - Warehouse Street - File No. 2-04-26",today)
        self.assertEqual(row["application_ids"],["2-04-26"])
        row=parse("St. Thomas",st,"File No. 34-T-26503 - Proposed Draft Plan of Subdivision - Moore Street",today)
        self.assertEqual(row["application_ids"],["34-T-26503"])
        strat="https://www.stratford.ca/live-here/building-and-planning-services/planning"
        row=parse("Stratford",strat,"Official Plan Amendment and Zoning 31T26-001 & OPA1-26 & Z10-26",today)
        self.assertEqual(row["application_ids"],["31T26-001","OPA1-26","Z10-26"])
        self.assertFalse(row["publication"])
    def test_st_thomas_site_plan_register(self):
        url="https://www.stthomas.ca/business-development/planning-and-development/current-planning-applications/"
        today=dt.date(2026,12,1)
        for heading, ident in (("SPC 15-26 – 115 Edward Street","SPC-15-26"),
                               ("SPC-11-26 - 1055 Talbot Street","SPC-11-26"),
                               ("SPC 14-26 – Centre Street (Lots 8-14)","SPC-14-26")):
            row=parse("St. Thomas",url,heading+"\nPublic Hearing Notice December 15, 2026",today)
            self.assertEqual(row["application_ids"],[ident])
            self.assertEqual(row["source_notice_date"],"")
            self.assertFalse(row["publication"])
        self.assertIsNone(parse("St. Thomas",url,"Council meeting\nSPC 15-26",today))
    def test_wrong_host(self):
        with self.assertRaises(ValueError):
            parse("Cornwall","https://example.com/en/news/posts/test/","Zoning Z-05-26",dt.date(2026,11,30))
if __name__=="__main__":
    unittest.main()
