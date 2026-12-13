import unittest
from gta_corporate_signal_consolidation import build
from gta_corporate_intelligence_collector import contextual_signals, document_signals

def row(i,text,cik="1823255"):
    return {"signal_id":str(i),"cik":cik,"accession":str(i),"source_url":"https://www.sec.gov/example/"+str(i),"evidence_excerpt":text}
class ConsolidationTests(unittest.TestCase):
    def test_preserve_every_reference(self):
        text="Fenn-Gib detailed engineering continues, with the company evaluating equipment specifications and procurement requirements before its planned construction decision. "
        result=build([row(1,text+"Review underway."),row(2,text),row(3,text+"Review underway.")])
        self.assertEqual(result["excerpt_group_count"],1)
        self.assertEqual(result["raw_signal_count"],3)
        self.assertEqual(len(result["groups"][0]["evidence_refs"]),3)
    def test_differing_numbers_not_merged(self):
        prefix="Fenn-Gib engineering continues, with the company evaluating equipment specifications and procurement requirements before its planned construction decision. Capacity: "
        r=build([row(1,prefix+"200 tonnes"),row(2,prefix+"300 tonnes"),row(3,prefix+"200 tonnes","1641229")])
        self.assertEqual(r["excerpt_group_count"],3)
    def test_background_and_non_ontario(self):
        r=build([row(1,"Mayfair Gold is a Canadian development-stage gold company."),row(2,"Facilities near the Niagara River support expansion in New York and Pennsylvania.","70145")])
        self.assertEqual(r["qualification_counts"],{"BACKGROUND_VERIFY_MILESTONE":1,"NON_ONTARIO_CONTEXT_HELD":1})
    def test_named_project_context(self):
        line="Springpole Gold Project received environmental assessment approval. Detailed engineering includes an all-weather access road and construction camp."
        rows=list(contextual_signals([line],"1641229"))
        self.assertTrue(rows)
        self.assertIn("construction camp",rows[0][2])
        self.assertFalse(list(contextual_signals([line],"999")))
        self.assertFalse(list(contextual_signals(["Springpole Gold Project","Texas plant procurement"],"1641229")))
        result,gaps=document_signals(("<p>"+line+"</p>").encode(),"https://www.sec.gov/example.htm",cik="1641229")
        self.assertTrue(result)
        self.assertFalse(gaps)
if __name__=="__main__":unittest.main()
