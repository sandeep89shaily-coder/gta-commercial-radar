import unittest
from gta_alberta_csv_diagnostic import inspect_csv

class AlbertaCSVTest(unittest.TestCase):
    def test_summary_not_records(self):
        result = inspect_csv(b"ID,Applicant,Date\n1,Private Name,2026-11-30\n2,,\n")
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["columns"][1]["populated"], 1)
        self.assertNotIn("Private Name", str(result))

    def test_invalid_csv(self):
        for raw in (b"<html>error</html>", b"ID,id\n1,2", b"ID,Name\n1"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inspect_csv(raw)

if __name__ == "__main__":
    unittest.main()
