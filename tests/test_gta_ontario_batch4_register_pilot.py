import unittest
from gta_ontario_batch4_register_pilot import parse

class Batch4Tests(unittest.TestCase):
    def test_innisfil(self):
        text="Application Type | Class 3 Variation\nFile Number | CPP-2026-011\nMunicipal Address | 2315 Example Road"
        rows=parse("Innisfil",text+"\n"+text)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["application_ids"],["CPP-2026-011"])
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(parse("Innisfil",text+"\n"+text.replace("2315","2317")),[])
    def test_clarington(self):
        text="## File numbers\nZoning: ZBA2022-0007\nSubdivision: S-C-2022-0005\n## Contact"
        rows=parse("Clarington",text)
        self.assertEqual(rows[0]["application_ids"],["S-C-2022-0005","ZBA2022-0007"])
        self.assertFalse(rows[0]["commercial_candidate"])
        with self.assertRaises(ValueError):
            parse("Clarington",text+"\n"+text)
    def test_current_clarington_button_and_subdivision_number(self):
        text="#### [Button: File numbers ]\n* Draft Plan of Subdivision: SC-2026-0009\n#### [Button: Privacy ]\nSC-2026-9999"
        url="https://www.claringtonconnected.ca/2499NashRoad"
        rows=parse("Clarington",text,url)
        self.assertEqual(rows[0]["application_ids"],["S-C-2026-0009"])
        self.assertEqual(rows[0]["source_url"],url)
        self.assertFalse(rows[0]["publication"])
        with self.assertRaises(ValueError):
            parse("Clarington",text,"https://www.claringtonconnected.ca.evil.example/2499NashRoad")
    def test_missing_address(self):
        self.assertEqual(parse("Innisfil","File Number | CPP-2026-011"),[])
if __name__=="__main__":
    unittest.main()
