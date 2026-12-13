import unittest
from gta_federal_news_commercial_review import build,classify
def r(title,slug="test",agency="economic-development-southern-ontario",date="2026-12-04"):
    return {"title":title,"source_url":f"https://www.canada.ca/en/{agency}/news/{slug}.html","publisher_reported_date":date}
class CommercialReviewTests(unittest.TestCase):
    def test_preserve_and_pair(self):
        rows=[r("Fifteen businesses in Peel Region receive Government of Canada support","a"),r("Government of Canada supports growth and competitiveness in Peel Region","b")]
        x=build(rows)
        self.assertEqual(x["group_count"],1)
        self.assertEqual(x["groups"][0]["records"],rows)
        self.assertFalse(x["groups"][0]["verified_project"])
    def test_do_not_pair_different_date(self):
        x=build([r("Fifteen businesses in Peel Region receive support","a"),r("Government of Canada supports growth and competitiveness in Peel Region","b",date="2026-12-05")])
        self.assertEqual(x["group_count"],2)
    def test_hold_context(self):
        self.assertEqual(classify(r("Death of an inmate from Bath Institution",agency="correctional-service")),"UNRELATED_NOTICE_HELD")
        self.assertEqual(classify(r("Federal government invests in active transportation in Halifax")),"NON_ONTARIO_CONTEXT_HELD")
        self.assertEqual(classify(r("Minister to announce investments")),"ANNOUNCEMENT_OR_POLICY_NOTICE_HELD")
    def test_keep_program_separately(self):
        self.assertEqual(classify(r("Canada secures new critical minerals projects")),"PROGRAM_OR_MULTI_PROJECT_REVIEW")
        self.assertEqual(classify(r("Canada invests in Ontario’s electricity grid")),"COMMERCIAL_RESEARCH_REVIEW")
if __name__=="__main__":unittest.main()
