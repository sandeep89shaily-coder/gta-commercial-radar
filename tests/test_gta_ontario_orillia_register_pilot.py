import unittest
from gta_ontario_orillia_register_pilot import parse

class OrilliaTests(unittest.TestCase):
    def test_multiple_files(self):
        rows=parse("Application Type & File Number(s): Zoning (File No. D14-926) and Site Plan (File No. D11-385)\nStatus: Under Review\nOwner: Example")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["application_ids"],["D11-385","D14-926"])
        self.assertFalse(rows[0]["publication"])
        self.assertNotIn("Example",str(rows))
    def test_alternate_label_and_conflict(self):
        a="Application Type & File Nos.: Zoning D14-956\nStatus: Under Review"
        self.assertEqual(len(parse(a)),1)
        self.assertEqual(parse(a+"\n"+a.replace("Under Review","Withdrawn")),[])
    def test_status_does_not_leak_from_next_application(self):
        rows=parse('Application Type & File Nos.: D14-100\nApplication Type & File Nos.: D14-200\nStatus: Under Review')
        self.assertEqual([r['application_ids'] for r in rows],[['D14-200']])
    def test_missing_identity(self):
        self.assertEqual(parse("Application Type & File Nos.: Zoning\nStatus: Under Review"),[])
if __name__=="__main__":
    unittest.main()
