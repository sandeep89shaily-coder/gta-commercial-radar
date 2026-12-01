import csv
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path
from gta_ontario_infrastructure_reference import parse,fetch,run,FIELDS,PACKAGE,RESOURCE,BASE,API

def sample():
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=FIELDS);w.writeheader()
    row={k:"" for k in FIELDS}
    row.update({"Community":"St Thomas","Project":"Water treatment upgrade","Status":"Planning",
                "Address":"10 Example Road","Area":"Woodstock","Target Completion Date":"2028-01-01",
                "Estimated Total Budget ($)":"1000000"})
    w.writerow(row);w.writerow(row)
    w.writerow(dict(row,Community="London"))
    return s.getvalue().encode()

class InfrastructureReferenceTests(unittest.TestCase):
    def test_scope_and_identity(self):
        count,rows=parse(sample(),"https://example.com/data")
        self.assertEqual(count,3)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["city"],"St. Thomas")
        self.assertEqual(rows[0]["beneficiary_area"],"Woodstock")
        self.assertEqual(rows[0]["source_publication_date"],"")
        self.assertEqual(rows[0]["identity_state"],"PROJECT_REFERENCE_NOT_APPLICATION_ID")
        self.assertFalse(rows[0]["publication"])
    def test_exact_resource_and_licence(self):
        url=f"{BASE}/dataset/{PACKAGE}/resource/{RESOURCE}/download/ontbuilds-communities-20260914.csv"
        calls=[]
        def robots(base,urls):calls.extend(urls)
        def download(u,**kwargs):
            if u==API:
                return json.dumps({"success":True,"result":{"id":PACKAGE,"license_id":"OGL-ON-1.0",
                    "resources":[{"id":RESOURCE,"url":url,"last_modified":"2026-09-16"}]}}).encode()
            self.assertEqual(u,url)
            return sample()
        total,rows,modified=fetch(download,robots)
        self.assertEqual((total,len(rows),modified),(3,1,"2026-09-16"))
        self.assertEqual(calls,[API,url])
        def denied(u,**kwargs):
            raise ValueError("HTTP_429")
        with self.assertRaisesRegex(ValueError,"HTTP_429"):
            fetch(denied,robots)
    def test_monthly_failure_preserves_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def good():return (3,parse(sample(),"https://example.com")[1],"2026-09-16")
            first=run(root,dt.date(2026,12,1),good)
            self.assertEqual(first["reference_rows"],1)
            self.assertFalse(first["municipal_live_coverage"])
            def denied():raise ValueError("HTTP_429")
            self.assertEqual(run(root,dt.date(2026,12,2),denied)["status"],"MONTHLY_ATTEMPT_ALREADY_RECORDED")
            second=run(root,dt.date(2027,1,1),denied)
            self.assertEqual(second["status"],"FAILED_OR_HELD")
            self.assertTrue((root/"PROJECT_REFERENCE_ONLY.json").exists())
            self.assertFalse(second["current_snapshot"])
