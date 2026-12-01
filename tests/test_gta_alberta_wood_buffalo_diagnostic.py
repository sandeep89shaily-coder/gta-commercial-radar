import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from gta_alberta_wood_buffalo_diagnostic import inspect

class WoodBuffaloDiagnosticTest(unittest.TestCase):
    def test_schema_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture.xlsx"
            with ZipFile(p, "w") as z:
                z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Permits" r:id="rId1"/></sheets></workbook>')
                z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
                z.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c r="A1" t="inlineStr"><is><t>Permit ID</t></is></c></row><row><c r="A2"><v>12345</v></c></row></sheetData></worksheet>')
            report = inspect(p)
            self.assertEqual(report["sheets"][0]["nonempty_row_elements"], 2)
            self.assertEqual(report["sheets"][0]["first_row_cell_references"], ["A1"])
            self.assertFalse(report["publication"])
            self.assertFalse(report["record_collection"])
            self.assertNotIn("12345", str(report))

if __name__ == "__main__":
    unittest.main()
