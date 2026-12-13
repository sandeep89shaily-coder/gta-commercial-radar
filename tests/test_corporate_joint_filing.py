import unittest
from gta_corporate_intelligence_collector import exhibit_documents
ACC="000117184326007758"
INDEX="https://www.sec.gov/Archives/edgar/data/2155396/"+ACC+"/0001171843-26-007758-index.htm"
def fixture(href):
    return '<table summary="Document Format Files"><tr><td>2</td><td>Release</td><td><a href="'+href+'">exh_991.htm</a></td><td>EX-99.1</td><td>16755</td></tr></table>'
class JointFilingTests(unittest.TestCase):
    def test_joint_filer(self):
        link="/Archives/edgar/data/1406234/"+ACC+"/exh_991.htm"
        rows,skipped=exhibit_documents(fixture(link),INDEX)
        self.assertEqual(rows,[("EX-99.1","https://www.sec.gov"+link)])
        self.assertFalse(skipped)
    def test_other_accession_and_external_rejected(self):
        for link in ["/Archives/edgar/data/1406234/000117184326007581/exh_991.htm","https://example.org/Archives/edgar/data/1406234/"+ACC+"/exh_991.htm","https://www.sec.gov:8443/Archives/edgar/data/1406234/"+ACC+"/exh_991.htm","/Archives/edgar/data/1406234/"+ACC+"/nested/exh_991.htm"]:
            rows,skipped=exhibit_documents(fixture(link),INDEX)
            self.assertFalse(rows)
            self.assertEqual(len(skipped),1)
if __name__=="__main__":unittest.main()
