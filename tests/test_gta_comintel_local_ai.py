import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from gta_comintel_local_ai import run, discover, source_rows, expansion_rows, targeted_expansion_evidence, EXPANSION_INPUT, CHAT, SEARCH, INPUTS

class LocalResearchTests(unittest.TestCase):
    def test_bounded_search_and_dedup(self):
        calls = []
        def fake(url, body, key=None, timeout=90):
            calls.append((url, body, key))
            return {"results":[{"url":"https://example.com/a","content":"evidence"},
                               {"url":"http://example.com/b","content":"reject"},
                               {"url":"https://user:pass@example.com","content":"reject"}]}
        sources, attempts, failures = discover("test-secret", dt.date(2026,11,30), fake)
        self.assertEqual((len(sources), attempts, failures),(1,3,0))
        self.assertTrue(all(c[1]["start_date"]=="2026-11-26" for c in calls))
        self.assertTrue(all(c[1]["search_depth"]=="basic" for c in calls))

    def test_integration_and_no_secret_in_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            results=root/"results"
            results.mkdir()
            csv=results/INPUTS[0]
            today=dt.date.today()
            csv.write_text("city,project_or_company,source_url,source_event_date\nToronto,Sample,https://example.com/r,"+today.isoformat()+"\n")
            calls=[]
            def fake(url, body, key=None, timeout=90):
                calls.append((url,key))
                if url==SEARCH:
                    return {"results":[{"url":"https://example.com/s","content":"sample evidence"}]}
                self.assertEqual(url, CHAT)
                self.assertIsNone(key)
                return {"model":"qwen3:8b","message":{"content":"Research only: check source."},"done_reason":"stop","eval_count":10,"prompt_eval_count":20,"eval_duration":1000}
            out=root/"out"
            self.assertEqual(run(results,out,"test-secret",today,call=fake),0)
            status=json.loads((out/"status.json").read_text())
            self.assertEqual(status["radar_rows"],1)
            self.assertEqual(status["search_sources"],1)
            self.assertEqual(status["reported_models"],["qwen3:8b"])
            self.assertEqual(status["generated_tokens"],20)
            self.assertFalse(status["verified_for_publication"])
            self.assertEqual(status["verified_buyers"],0)
            for p in out.iterdir():
                self.assertNotIn("test-secret",p.read_text())
            self.assertEqual(len(list(results.iterdir())),1)

    def test_local_only_full_list_no_search_cap_or_missing_url_drop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); results=root/"results"; results.mkdir()
            today=dt.date.today()
            rows=["city,source_project_id,source_url,source_event_date"]
            rows += [f"Toronto,{i},,{today.isoformat()}" for i in range(25)]
            rows += ["Toronto,old,,2020-01-01"]
            (results/INPUTS[0]).write_text("\n".join(rows)+"\n")
            (results/INPUTS[1]).write_text("\n".join(rows)+"\n")
            calls=[]
            def fake(url, body, key=None, timeout=90):
                self.assertEqual(url, CHAT); self.assertIsNone(key)
                calls.append(body)
                return {"message":{"content":"Internal review"},"done_reason":"stop"}
            out=root/"out"
            self.assertEqual(run(results,out,None,today,call=fake),2)
            status=json.loads((out/"status.json").read_text())
            self.assertEqual(status["radar_rows"],25)
            self.assertEqual(status["missing_source_links"],25)
            self.assertEqual(status["qwen_calls"],7)
            self.assertEqual(status["search_attempts"],0)
            self.assertFalse(status["verified_for_publication"])

    def test_expansion_freshness_scope_and_stale_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); results=root/"results"; results.mkdir()
            today=dt.date.today()
            p=results/EXPANSION_INPUT; p.parent.mkdir()
            ottawa=dict(city="Ottawa",record_id="A1",publication=False,
                        source_url="https://example.com/ottawa",
                        scope_verification_required=True,commercial_candidate=False,
                        raw_source_dates={"APPLICATION_DATE":today.isoformat()})
            welland=dict(city="Welland",record_id="P1",publication=False,
                         source_url="https://example.com/welland",
                         commercial_candidate=True,identity_state="PARCEL_ROW_ID_NOT_APPLICATION_ID",
                         raw_source_dates={"DateRecd":int(dt.datetime.combine(today,dt.time(12),dt.timezone.utc).timestamp()*1000)})
            items=[ottawa,welland,dict(ottawa,record_id="old",raw_source_dates={"APPLICATION_DATE":"2020-01-01"}),
                   dict(ottawa,record_id="future",raw_source_dates={"APPLICATION_DATE":(today+dt.timedelta(days=1)).isoformat()})]
            p.write_text(json.dumps(items))
            report={"new_live_verified":2,"live_review_rows":len(items),
                    "coverage":[{"city":c,"live_collection":True} for c in ("Ottawa","Welland")]}
            rows,stats=expansion_rows(results,today,report)
            self.assertEqual(len(rows),2)
            self.assertEqual(stats["outside_window_or_undated"],2)
            self.assertFalse(rows[0]["commercial_candidate"])
            self.assertEqual(rows[1]["identity_state"],"PARCEL_ROW_ID_NOT_APPLICATION_ID")
            self.assertTrue(all(r["source_publication_date"]=="" for r in rows))
            self.assertIn("NOT_FIRST_PUBLICATION",rows[1]["source_event_date_basis"])
            with self.assertRaises(ValueError):
                expansion_rows(results,today,report,dt.datetime.now().astimezone()+dt.timedelta(hours=1))
            with self.assertRaises(ValueError):
                expansion_rows(results,today,dict(report,live_review_rows=99))
            calls=[]
            def fake(url, body, key=None, timeout=90):
                calls.append(body)
                return {"model":"qwen3:8b","message":{"content":"Review only"},"done_reason":"stop"}
            self.assertEqual(run(results,root/"out",day=today,call=fake,expansion_report=report,radar_enabled=False),0)
            status=json.loads((root/"out"/"status.json").read_text())
            self.assertEqual(status["base_radar_rows"],0)
            self.assertEqual(status["expansion"]["fresh_rows"],2)
            self.assertEqual(status["qwen_calls"],1)
            self.assertFalse(status["verified_for_publication"])
    def test_targeted_queries_linked_to_candidate_and_dedup(self):
        rows=[
            dict(id="R1",city="Ottawa",source_project_id="D07-12-26-0001",address_or_company_site_unverified="10 Example Road",input_file=EXPANSION_INPUT),
            dict(id="R2",city="Welland",source_project_id="777",address_or_company_site_unverified="20 Example Road",input_file=EXPANSION_INPUT),
            dict(id="R3",city="Welland",source_project_id="778",address_or_company_site_unverified="20 Example Road",input_file=EXPANSION_INPUT),
            dict(id="R4",city="Toronto",source_project_id="other",input_file=INPUTS[0])]
        calls=[]
        def fake(url,body,key=None,timeout=90):
            self.assertEqual(url,SEARCH)
            self.assertNotIn("start_date",body)
            calls.append(body["query"])
            return {"results":[{"url":"https://example.com/detail","content":"Unverified scope evidence"},
                               {"url":"http://example.com/reject","content":"unsafe URL"}]}
        found,attempts,failures=targeted_expansion_evidence(rows,"test-secret",fake)
        self.assertEqual((attempts,failures),(2,0))
        self.assertIn("D07-12-26-0001",calls[0])
        self.assertIn("20 Example Road",calls[1])
        self.assertNotIn("777",calls[1])
        self.assertEqual(set(found),{"R1","R2","R3"})
        self.assertEqual(found["R3"][0]["id"],"T3-1")
        self.assertEqual(found["R3"][0]["candidate_id"],"R3")
        self.assertEqual(found["R3"][0]["match_state"],"SEARCH_MATCH_UNVERIFIED")
        self.assertNotIn("test-secret",str(found))
        def failure(*args,**kwargs):
            raise OSError("provider unavailable")
        self.assertEqual(targeted_expansion_evidence(rows,"secret",failure),({},1,1))

    def test_failure_and_stale_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            results=root/"results"
            results.mkdir()
            (results/INPUTS[0]).write_text("city,source_url\nToronto,https://example.com/r\n")
            today=dt.date.today()
            later=dt.datetime.now().astimezone()+dt.timedelta(hours=1)
            self.assertEqual(source_rows(results,today,later),[])
            def fake(*args,**kwargs):
                raise OSError("search unavailable")
            out=root/"out"
            self.assertEqual(run(results,out,"dummy",today,later,call=fake),2)
            status=json.loads((out/"status.json").read_text())
            self.assertEqual(status["status"],"NO_EVIDENCE_REVIEW_REQUIRED")
            self.assertEqual(status["search_attempts"],1)

if __name__=="__main__":
    unittest.main()
