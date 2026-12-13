import unittest,json,tempfile
from pathlib import Path
import gta_official_source_diagnostic as d
class DiagnosticTests(unittest.TestCase):
    def test_csv_header(self):
        self.assertEqual(d.inspect(b'ID,Name,Province\n1,Test,ON\n',"csv")["columns"],["ID","Name","Province"])
    def test_arcgis_layers(self):
        self.assertEqual(d.inspect(b'{"layers":[{"id":1,"name":"Projects"}]}',"arcgis")["layers"][0]["id"],1)
    def test_error_responses(self):
        for data,kind in [(b'<html>Error</html>',"csv"),(b'{"error":{"code":403}}',"arcgis")]:
            with self.assertRaises(ValueError):d.inspect(data,kind)
        self.assertFalse(d.allowed("https://example.org/file"))
    def test_partial_source_failure(self):
        def fetch(url,kind):
            if kind=="csv":return b"ID,Name,Province\n",True,url
            raise OSError("offline")
        with tempfile.TemporaryDirectory() as folder:
            r=d.run(Path(folder)/"status.json",fetcher=fetch)
            self.assertEqual(r["sources"]["HICC_CSV"]["status"],"HEADER_OBSERVED")
            self.assertEqual(r["sources"]["IAAC_SERVICE"]["status"],"HELD")
            self.assertFalse(r["full_data_downloaded"])
if __name__=="__main__":unittest.main()
