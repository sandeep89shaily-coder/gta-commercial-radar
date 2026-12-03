import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import json
from gta_ontario_expansion_daily import run, GROUPS

class ExpansionTest(unittest.TestCase):
    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_no_permission_no_live_claim(self, call):
        call.return_value.stdout="{}"
        call.return_value.returncode=0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=run(root/"results",root)
            self.assertEqual(len(GROUPS),20)
            self.assertEqual(r["configured_total"],51)
            self.assertEqual(r["new_live_verified"],0)
            self.assertEqual(next(c for c in r["coverage"] if c["city"]=="Belleville")["status"],"PERMISSION_REQUIRED_NONCOMMERCIAL_TERMS")
            self.assertEqual(r["authorized_snapshot_rows"],0)
            self.assertFalse(r["publication"])
            self.assertEqual(call.call_count,10)
            self.assertIn("infrastructure_reference",r)
            self.assertEqual(r["access_requests"]["municipalities"],20)
            self.assertEqual(r["access_requests"]["emails_sent"],0)
            self.assertTrue((root/"results"/"ONTARIO_EXPANSION_REVIEW"/"ACCESS_REQUESTS"/"GTA_RADAR_GGH_SOURCE_ACCESS_REQUESTS.csv").exists())
            self.assertTrue((root/"results"/"ONTARIO_EXPANSION_REVIEW"/"EXPANSION_STATUS.json").exists())
    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_live_ottawa_count_and_output_are_independent_of_snapshot(self,call):
        from types import SimpleNamespace
        def fake(cmd,**kwargs):
            if "gta_ontario_ottawa_kingston_pilot.py" in Path(cmd[1]).name:
                target=Path(cmd[cmd.index("--output")+1])
                (target/"OTTAWA_PLANNING_RESEARCH_ONLY.json").write_text(json.dumps([{"city":"Ottawa","publication":False,"scope_verification_required":True}]))
                return SimpleNamespace(returncode=1,stdout=json.dumps({"Ottawa":{"status":"OK","source_rows":12,"commercial_candidates":0,"scope_verification_queue":1}}))
            return SimpleNamespace(returncode=0,stdout="{}")
        call.side_effect=fake
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); r=run(root/"results",root)
            self.assertEqual(r["new_live_verified"],1)
            self.assertEqual(r["live_review_rows"],1)
            self.assertEqual(r["authorized_snapshot_rows"],0)
            self.assertFalse(r["publication"])

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_kingston_independent_of_ottawa_and_belleville_held(self,call):
        from types import SimpleNamespace
        def fake(cmd,**kwargs):
            if "gta_ontario_ottawa_kingston_pilot.py" in Path(cmd[1]).name:
                self.assertIn("Kingston",cmd)
                self.assertNotIn("Belleville",cmd)
                target=Path(cmd[cmd.index("--output")+1])
                (target/"KINGSTON_PLANNING_RESEARCH_ONLY.json").write_text(json.dumps([{"city":"Kingston","publication":False}]))
                return SimpleNamespace(returncode=1,stdout=json.dumps({"Ottawa":{"status":"FAILED_OR_HELD"},"Kingston":{"status":"OK","source_rows":7,"commercial_candidates":1}}))
            return SimpleNamespace(returncode=0,stdout="{}")
        call.side_effect=fake
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); r=run(root/"results",root)
            coverage={c["city"]:c for c in r["coverage"]}
            self.assertEqual(r["new_live_verified"],1)
            self.assertEqual(r["live_review_rows"],1)
            self.assertFalse(coverage["Ottawa"]["live_collection"])
            self.assertTrue(coverage["Kingston"]["live_collection"])
            self.assertFalse(coverage["Belleville"]["live_collection"])

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_kingston_permit_lane_can_recover_independently(self,call):
        from types import SimpleNamespace
        def fake(cmd,**kwargs):
            if "gta_ontario_ottawa_kingston_pilot.py" in Path(cmd[1]).name:
                self.assertIn("Kingston permits",cmd)
                target=Path(cmd[cmd.index("--output")+1])
                (target/"KINGSTON PERMITS_PLANNING_RESEARCH_ONLY.json").write_text(json.dumps([{"city":"Kingston","publication":False,"identity_state":"BUILDING_PERMIT_NUMBER"}]))
                return SimpleNamespace(returncode=1,stdout=json.dumps({"Kingston":{"status":"FAILED_OR_HELD"},"Kingston permits":{"status":"OK","source_rows":7,"commercial_candidates":1}}))
            return SimpleNamespace(returncode=0,stdout="{}")
        call.side_effect=fake
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); r=run(root/"results",root)
            k=next(x for x in r["coverage"] if x["city"]=="Kingston")
            self.assertEqual(r["new_live_verified"],1)
            self.assertEqual(k["source_rows"],7)
            self.assertEqual(k["live_source_results"]["Kingston"]["status"],"FAILED_OR_HELD")
            self.assertTrue(k["live_collection"])
            self.assertFalse(r["publication"])

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_welland_independent_live_count(self,call):
        from types import SimpleNamespace
        def fake(cmd,**kwargs):
            if "gta_ontario_ottawa_kingston_pilot.py" in Path(cmd[1]).name:
                self.assertIn("Welland",cmd)
                target=Path(cmd[cmd.index("--output")+1])
                (target/"WELLAND_PLANNING_RESEARCH_ONLY.json").write_text(json.dumps([{"city":"Welland","publication":False,"identity_state":"PARCEL_ROW_ID_NOT_APPLICATION_ID"}]))
                return SimpleNamespace(returncode=1,stdout=json.dumps({"Welland":{"status":"OK","source_rows":6,"commercial_candidates":1}}))
            return SimpleNamespace(returncode=0,stdout="{}")
        call.side_effect=fake
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); r=run(root/"results",root)
            self.assertEqual(r["new_live_verified"],1)
            self.assertEqual(r["live_review_rows"],1)
            self.assertFalse(r["publication"])
            self.assertTrue(next(c for c in r["coverage"] if c["city"]=="Welland")["live_collection"])

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_regional_reference_not_counted_as_municipal_live(self,call):
        from types import SimpleNamespace
        def fake(cmd,**kwargs):
            if "gta_staged_durham_sources.py" in Path(cmd[1]).name:
                self.assertIn("--planning-only",cmd)
                return SimpleNamespace(returncode=0,stdout=json.dumps({"clarington_regional_reference_rows":21,"clarington_current_snapshot_rows":21,"sources":[{"source_id":"durham_planit_opa","status":"BASELINED"}]}))
            return SimpleNamespace(returncode=0,stdout="{}")
        call.side_effect=fake
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); report=run(root/"results",root)
            clarington=next(c for c in report["coverage"] if c["city"]=="Clarington")
            self.assertEqual(clarington["regional_reference"]["current_snapshot_rows"],21)
            self.assertFalse(clarington["live_collection"])
            self.assertFalse(clarington["regional_reference"]["complete_local_coverage"])
            self.assertEqual(report["new_live_verified"],0)

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_provincial_references_not_counted_as_municipal_live_or_fresh(self,call):
        from types import SimpleNamespace
        for current in (True,False):
            with self.subTest(current=current), tempfile.TemporaryDirectory() as tmp:
                def fake(cmd,**kwargs):
                    data={}
                    if "gta_ontario_infrastructure_reference.py" in Path(cmd[1]).name:
                        data=dict(status="COLLECTED_REFERENCE_ONLY" if current else "MONTHLY_ATTEMPT_ALREADY_RECORDED",
                                  current_snapshot=current,city_counts={"Fort Erie":4,"Port Colborne":2,"Kingston":0,"Unknown":10,"Belleville":True})
                    return SimpleNamespace(returncode=0,stdout=json.dumps(data))
                call.side_effect=fake
                root=Path(tmp); report=run(root/"results",root)
                cities={v["city"]:v for v in report["coverage"]}
                for city,count in (("Fort Erie",4),("Port Colborne",2),("Kingston",0)):
                    ref=cities[city]["provincial_infrastructure_reference"]
                    self.assertEqual(ref["retained_rows"],count)
                    self.assertEqual(ref["current_snapshot_rows"],count if current else 0)
                    self.assertFalse(ref["publication"])
                    self.assertFalse(ref["complete_local_coverage"])
                    self.assertFalse(cities[city]["live_collection"])
                    self.assertEqual(cities[city]["records"],0)
                self.assertNotIn("provincial_infrastructure_reference",cities["Belleville"])
                self.assertEqual(report["new_live_verified"],0)
                self.assertFalse(report["publication"])

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_approved_csv_alternatives_remain_snapshot_only(self,call):
        call.return_value.stdout="{}"
        call.return_value.returncode=0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); inbox=root/"ONTARIO_AUTHORIZED_INPUTS"; inbox.mkdir()
            (inbox/"export.csv").write_text("ref,address,description,category,status,private_contact\nA-1,10 Example Road,Warehouse expansion,Industrial,Active,NOT_FOR_EXPORT\n",encoding="utf-8")
            (inbox/"mapping.json").write_text(json.dumps({"id":"ref","address":"address","description":"description","category":"category","status":"status"}),encoding="utf-8")
            entries=[dict(city=c,format="csv",authorized=True,rights_evidence="Test authorization only",
                          snapshot="export.csv",mapping="mapping.json") for c in ("Kingston","Belleville","Quinte West")]
            (inbox/"manifest.json").write_text(json.dumps(entries),encoding="utf-8")
            result=run(root/"results",root)
            self.assertEqual(result["authorized_snapshot_rows"],3)
            self.assertEqual(result["new_live_verified"],0)
            self.assertFalse(result["publication"])
            out=(root/"results"/"ONTARIO_EXPANSION_REVIEW"/"EXPANSION_RECORDS_REVIEW_ONLY.json").read_text()
            self.assertNotIn("NOT_FOR_EXPORT",out)
            self.assertEqual({r["city"] for r in json.loads(out)},{"Kingston","Belleville","Quinte West"})
            self.assertTrue(all(r["input_provenance"]=="AUTHORIZED_LOCAL_SNAPSHOT" and not r["publication"] for r in json.loads(out)))
            entries[0].pop("mapping")
            (inbox/"manifest.json").write_text(json.dumps(entries),encoding="utf-8")
            result=run(root/"results",root)
            self.assertEqual(result["authorized_snapshot_rows"],2)
            self.assertEqual(len(result["input_errors"]),1)

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_oxford_county_csv_shared_authorized_snapshot(self,call):
        call.return_value.stdout="{}"
        call.return_value.returncode=0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); inbox=root/"ONTARIO_AUTHORIZED_INPUTS"; inbox.mkdir()
            cities=("Woodstock","Ingersoll","Tillsonburg")
            (inbox/"county.csv").write_text("id,municipality,address,description,category,status\n"+"".join(f"A-1,{city},10 Example Road,Warehouse expansion,Industrial,Active\n" for city in cities),encoding="utf-8")
            (inbox/"mapping.json").write_text(json.dumps({k:k for k in ("id","municipality","address","description","category","status")}),encoding="utf-8")
            entries=[dict(city=city,format="csv",authorized=True,rights_evidence="Synthetic test only",snapshot="county.csv",mapping="mapping.json") for city in cities]
            (inbox/"manifest.json").write_text(json.dumps(entries),encoding="utf-8")
            report=run(root/"results",root)
            self.assertEqual(report["authorized_snapshot_rows"],3)
            self.assertEqual(report["new_live_verified"],0)
            self.assertFalse(report["publication"])
            coverage={v["city"]:v for v in report["coverage"]}
            for city in cities:
                self.assertEqual(coverage[city]["snapshot_records"],1)
                self.assertFalse(coverage[city]["live_collection"])
            entries[0]["authorized"]=False
            (inbox/"manifest.json").write_text(json.dumps(entries),encoding="utf-8")
            report=run(root/"results",root)
            self.assertEqual(report["authorized_snapshot_rows"],2)
            self.assertEqual(len(report["input_errors"]),1)

    @patch("gta_ontario_expansion_daily.subprocess.run")
    def test_unauthorized_snapshot_held(self,call):
        call.return_value.stdout="{}"
        call.return_value.returncode=0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            inbox=root/"ONTARIO_AUTHORIZED_INPUTS"
            inbox.mkdir()
            (inbox/"manifest.json").write_text(json.dumps([{"city":"Ottawa","snapshot":"bad.csv","authorized":False}]))
            r=run(root/"results",root)
            self.assertEqual(len(r["input_errors"]),1)
            self.assertEqual(r["authorized_snapshot_rows"],0)
