import io
import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from gta_official_lifecycle_inventories import parse, reconcile, run
from gta_monday_full_run import stages

class OfficialInventoryTests(unittest.TestCase):
    def test_ontario_builds(self):
        rows = parse(b"Project,Community,Status,Estimated Total Budget ($),Description\nPump station,Guelph,Planning,500000,Replacement\n", "ontario_builds")
        self.assertEqual(rows[0]["project"], "Pump station")
        self.assertEqual(rows[0]["source_budget_or_funding"], "500000")

    def test_federal_workbook_ontario_only(self):
        wb = Workbook()
        ws = wb.active
        ws.append(["Inventory 2025"])
        ws.append(["Project Name", "Province/Territory", "Location", "Status"])
        ws.append(["Test mine", "Ontario", "Sudbury", "Planning"])
        ws.append(["Other mine", "Quebec", "Rouyn", "Planning"])
        ws.append(["Cross-border", "Ontario / Quebec", "", "Planning"])
        b = io.BytesIO()
        wb.save(b)
        self.assertEqual([x["project"] for x in parse(b.getvalue(), "federal_major_projects")], ["Test mine"])

    def test_water_tables(self):
        html = b"<table><tr><th>Municipality Name</th><th>Project Title*</th><th>Provincial Funding</th></tr><tr><td>Guelph</td><td>Pump station</td><td>$100</td></tr></table>"
        for key in ("housing_water", "health_safety_water"):
            self.assertEqual(parse(html, key)[0]["source_budget_or_funding"], "$100")

    def test_minerals_ontario_only(self):
        html = b"<table><tr><th>Project</th><th>Province</th><th>Commodity</th></tr><tr><td>Mine A</td><td>Ontario</td><td>Lithium</td></tr><tr><td>Mine B</td><td>Quebec</td><td>Gold</td></tr></table>"
        self.assertEqual([x["project"] for x in parse(html, "critical_minerals")], ["Mine A"])

    def test_empty_challenge_is_not_coverage(self):
        with self.assertRaises(ValueError):
            parse(b"<html>Verify that you are not a robot</html>", "housing_water")

    def test_exact_match_is_review_only(self):
        status, ids = reconcile({"project": "Pump station", "location": "Guelph"},
                                [{"id": "LC-999", "name": "Pump station", "location": "Guelph"}])
        self.assertEqual((status, ids), ("EXACT_TEXT_MATCH_REVIEW", "LC-999"))

    def test_failed_sources_do_not_reuse_stale_rows(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            register = root / "register.json"
            register.write_text(json.dumps({"projects": []}), encoding="utf-8")
            def fail(_):
                raise OSError("offline")
            result = run(root, getter=fail, register=register)
            self.assertEqual(result["source_rows"], 0)
            self.assertEqual(result["new_projects_confirmed"], 0)
            self.assertEqual(result["status"], "PARTIAL_REVIEW_ONLY")

    def test_stage_opt_in_and_historical_excluded(self):
        def names(**kwargs):
            return [s[0] for s in stages(Path("workspace"), Path("results"), **kwargs)]
        self.assertNotIn("official_lifecycle_inventories", names())
        self.assertIn("official_lifecycle_inventories", names(official_inventories=True))
        self.assertNotIn("official_lifecycle_inventories", names(official_inventories=True, skip_collection=True))

if __name__ == "__main__":
    unittest.main()
