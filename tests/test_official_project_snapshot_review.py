import csv,json,tempfile,unittest
from pathlib import Path
import gta_official_project_snapshot_review as m
class SnapshotReviewTest(unittest.TestCase):
    def test_baseline_delta_and_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            mapping=root/"mapping.json"
            mapping.write_text(json.dumps({"project_id":"ID","name":"Project","province":"Province","status":"State"}))
            src=root/"data.csv"
            def write(rows):
                with src.open("w",newline="",encoding="utf-8") as f:
                    w=csv.writer(f);w.writerow(["ID","Project","Province","State"]);w.writerows(rows)
            write([["1","Water plant","ON","Planning"],["2","Rail expansion","Ontario","Approved"],["3","Other","BC","Planning"]])
            a=m.run("HICC_PROJECTS",src,mapping,root/"review",observed="2026-12-12")
            self.assertEqual(a["changes_count"],2)
            write([["1","Water plant","ON","Construction"]])
            b=m.run("HICC_PROJECTS",src,mapping,root/"review",observed="2026-12-13")
            self.assertEqual(b["changes_count"],1)
            self.assertEqual(b["missing_ids_review_only"],["2"])
            ledger=root/"review/GTA_RADAR_HICC_PROJECTS_SNAPSHOT.json"
            before=ledger.read_bytes()
            write([["1","Water plant","ON","Planning"],["1","Water plant","ON","Other"]])
            with self.assertRaises(ValueError):
                m.run("HICC_PROJECTS",src,mapping,root/"review",observed="2026-12-13")
            self.assertEqual(ledger.read_bytes(),before)
    def test_unknown_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"mapping.json").write_text("{}")
            with self.assertRaises(ValueError):
                m.run("IAAC_ASSESSMENTS",root/"data.csv",root/"mapping.json",root/"review")
if __name__=="__main__":unittest.main()
