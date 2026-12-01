import csv
import io
import unittest
from gta_alberta_major_projects import FIELDS, parse, compare

def sample(stage="Proposed", sector="Industrial", cost="50"):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerow({"ID": "1", "Name": "Example plant", "Sector": sector,
                     "Stage": stage, "Cost": cost, "Recently Added": "Yes",
                     "Developer": "Example company", "From Municipality": "Leduc County"})
    return stream.getvalue().encode()

class MajorProjectTests(unittest.TestCase):
    def test_baseline_and_change(self):
        first = compare(parse(sample()), None, "t1")
        self.assertEqual(first["1"]["change"], "BASELINE")
        self.assertEqual(first["1"]["source_event_date"], "")
        self.assertTrue(first["1"]["review_candidate"])
        second = compare(parse(sample(cost="55")), first, "t2")
        self.assertEqual(second["1"]["change"], "CHANGED")
        self.assertEqual(second["1"]["first_observed_at"], "t1")
        self.assertEqual(second["1"]["procurement_state"], "UNVERIFIED")

    def test_publisher_announced_stage(self):
        self.assertTrue(parse(sample(stage="Announced"))["1"]["review_candidate"])
        self.assertEqual(parse(sample(stage="Announced"))["1"]["source_event_date"], "")

    def test_closed_and_residential(self):
        self.assertFalse(parse(sample(stage="Completed"))["1"]["review_candidate"])
        self.assertFalse(parse(sample(sector="Residential"))["1"]["review_candidate"])

    def test_schema_drift(self):
        with self.assertRaises(ValueError):
            parse(b"ID,Name\n1,Test\n")
