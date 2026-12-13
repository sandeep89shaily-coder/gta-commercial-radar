import unittest
from gta_corporate_intelligence_collector import resolve_issuer
from gta_corporate_lifecycle_review import match_signal

PROJECTS=[
 {"project_id":"LC-191","name":"Fenn-Gib – Mayfair Gold","location":"East of Timmins"},
 {"project_id":"LC-018","name":"Electra Battery Materials","location":"Temiskaming Shores"},
 {"project_id":"LC-193","name":"Springpole – First Mining Gold","location":"Northwestern Ontario"},
]
class LiveQualityRepairTests(unittest.TestCase):
    def test_verified_cik_fallback(self):
        for symbol,cik in {"CCO":1009001,"CGI":1061574,"AECOM":868857,"PSTG":1474432}.items():
            self.assertEqual(resolve_issuer(symbol,{})["cik_str"],cik)
            with self.assertRaises(ValueError):
                resolve_issuer(symbol,{symbol:{"cik_str":999}})
    def test_dateline_not_project_location(self):
        row={"signal_id":"a","cik":"1907184","company":"Electra Battery Materials","location_mentioned":"Toronto","evidence_excerpt":"TORONTO, Nov. 19, 2026 – The company reports progress at its cobalt refinery."}
        result=match_signal(row,PROJECTS)
        self.assertEqual(result["candidates"][0]["project_id"],"LC-018")
        self.assertTrue(result["candidates"][0]["issuer_project_hint"])
        self.assertFalse(result["candidates"][0]["specific_location_match"])
        self.assertIn("PRESS_RELEASE_DATELINE_NOT_SITE",result["quality_flags"])
        self.assertIsNone(result["confirmed_project_id"])
    def test_background_is_not_a_milestone(self):
        row={"signal_id":"b","cik":"1823255","company":"Mayfair Gold","location_mentioned":"Ontario","evidence_excerpt":"Mayfair Gold is a Canadian development-stage gold company advancing Fenn-Gib."}
        r=match_signal(row,PROJECTS)
        self.assertIn("COMPANY_BACKGROUND_VERIFY_MILESTONE",r["quality_flags"])
        self.assertEqual(r["candidates"][0]["project_id"],"LC-191")
    def test_non_ontario_context_held(self):
        row={"signal_id":"c","cik":"70145","company":"National Fuel Gas","location_mentioned":"Niagara","evidence_excerpt":"Facilities near the Niagara River support expansion in New York and Pennsylvania."}
        r=match_signal(row,PROJECTS)
        self.assertEqual(r["status"],"NON_ONTARIO_CONTEXT_HELD")
        self.assertFalse(r["candidates"])
    def test_issuer_hint_not_name_only(self):
        r=match_signal({"signal_id":"d","cik":"1641229","company":"First Mining Gold","location_mentioned":"Ontario","evidence_excerpt":"Corporate administration update."},PROJECTS)
        self.assertFalse(r["candidates"])
if __name__=="__main__":unittest.main()
