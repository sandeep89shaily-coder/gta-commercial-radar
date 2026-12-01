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
                         [dict(name="unquieid",type="esriFieldTypeString"),dict(name="GLOBALID",type="esriFieldTypeString")],
                  advancedQueryCapabilities=dict(supportsPagination=True),maxRecordCount=1000)
        def download(url, **kwargs):
            return json.dumps(meta if url==LAYER else {"count":0}).encode()
        self.assertEqual(fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None),[])
        meta["dateFieldsTimeReference"]={"timeZone":"Unknown"}
        with self.assertRaises(ValueError):
            fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None)

    def test_observed_keys_identical_duplicates_and_conflicts(self):
        meta=dict(id=5,name="Development Permits",
                  fields=[dict(name=k,type=v) for k,v in FIELDS.items()]+
                         [dict(name="unquieid",type="esriFieldTypeString")],
                  advancedQueryCapabilities=dict(supportsPagination=True),maxRecordCount=1000)
        item=dict(unquieid="permit-parcel-fixture",ESRI_OID=1,PermitNumber="TEST",
                  Comments="Industrial warehouse",Type="DP",attIssueDate=1795900000000,
                  FULLADDRESS="Example Road",MUNICIPALITY="County of Grande Prairie")
        duplicate=False
        conflict=False
        def download(url,**kwargs):
            if url==LAYER: data=meta
            elif kwargs["params"].get("returnCountOnly"): data={"count":2}
            else: data={"features":[{"attributes":item},{"attributes":dict(item,ESRI_OID=1 if duplicate else 2,FULLADDRESS="Conflict" if conflict else item["FULLADDRESS"])}]}
            return json.dumps(data).encode()
        self.assertEqual(len(fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None)),2)
        duplicate=True
        raw=fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None)
        self.assertEqual(len(raw),2)
        self.assertEqual(raw[0],raw[1])
        conflict=True
        with self.assertRaisesRegex(ValueError,"conflicting_composite"):
            fetch(dt.date(2026,11,30),download=download,robots=lambda *args:None)
