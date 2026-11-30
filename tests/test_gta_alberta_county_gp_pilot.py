import datetime as dt
import unittest
import json
from gta_alberta_county_gp_pilot import research, fetch, LAYER
from gta_alberta_county_gp_diagnostic import FIELDS

class CountyGPPilotTests(unittest.TestCase):
    def test_research_only(self):
        instant=dt.datetime(2026,11,26,1,tzinfo=dt.timezone.utc)
        row=dict(GLOBALID="fixture",PermitNumber="TEST-1",Comments="Industrial warehouse",
                 Type="Commercial",attIssueDate=instant.timestamp()*1000,
                 FULLADDRESS="Example Industrial Road",MUNICIPALITY="County of Grande Prairie")
        rows,conflicts=research([row,dict(row,GLOBALID="fixture2")],dt.date(2026,11,30))
        self.assertEqual(len(rows),1)
        self.assertEqual(conflicts,0)
        self.assertEqual(rows[0]["issue_day_utc"],"2026-11-26")
        self.assertEqual(rows[0]["issue_day_alberta"],"2026-11-25")
        self.assertFalse(rows[0]["both_days_recent"])
        self.assertEqual(rows[0]["source_date"],"")
        self.assertFalse(rows[0]["publication"])
        self.assertEqual(research([row,dict(row,FULLADDRESS="Other")],dt.date(2026,11,30)),([],1))
        self.assertEqual(research([dict(row,Comments="Single detached house")],dt.date(2026,11,30)),([],0))

    def test_legacy_metadata_and_date_gate(self):
        meta=dict(id=5,name="Development Permits",
                  fields=[dict(name=k,type=v) for k,v in FIELDS.items()]+
                         [dict(name="GLOBALID",type="esriFieldTypeGUID")],
                  advancedQueryCapabilities=dict(supportsPagination=True),maxRecordCount=1000)
        def download(url, **kwargs):
            return json.dumps(meta if url==LAYER else {"count":0}).encode()
        self.assertEqual(fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None),[])
        meta["dateFieldsTimeReference"]={"timeZone":"Unknown"}
        with self.assertRaises(ValueError):
            fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None)
