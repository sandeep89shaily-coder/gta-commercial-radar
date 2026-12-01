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
    def test_wrong_host(self):
        with self.assertRaises(ValueError):
            parse("Cornwall","https://example.com/en/news/posts/test/","Zoning Z-05-26",dt.date(2026,11,30))
if __name__=="__main__":
    unittest.main()
