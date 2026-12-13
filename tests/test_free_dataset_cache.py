import datetime as dt,io,tempfile,unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch
import gta_free_dataset_cache as c
NOW=dt.datetime(2026,12,13,tzinfo=dt.timezone.utc)
DATA=(",".join(sorted(c.REQUIRED))+"\n"+",".join("x" for _ in c.REQUIRED)+"\n").encode()
class Response(io.BytesIO):
    status=200
    def __init__(self,data,length=None,etag='"example"'):
        super().__init__(data)
        self.headers={"Content-Length":str(len(data) if length is None else length),"ETag":etag}
    def geturl(self):return c.URL
class CacheTests(unittest.TestCase):
    def test_download_and_conditional(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            result=c.refresh(root,now=NOW,opener=lambda _:Response(DATA),max_bytes=10000)
            self.assertEqual(result["status"],"DOWNLOADED_SCHEMA_HEADER_VALIDATED")
            self.assertEqual((root/"grants.csv").read_bytes(),DATA)
            def unchanged(req):
                self.assertEqual(req.get_header("If-none-match"),'"example"')
                raise HTTPError(c.URL,304,"Not Modified",{},None)
            result=c.refresh(root,now=NOW+dt.timedelta(days=1),opener=unchanged,max_bytes=10000)
            self.assertEqual(result["status"],"NOT_MODIFIED")
            self.assertTrue(result["cache_available"])
    def test_invalid_download_retains_previous(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            c.refresh(root,now=NOW,opener=lambda _:Response(DATA),max_bytes=10000)
            result=c.refresh(root,now=NOW+dt.timedelta(days=1),opener=lambda _:Response(b"broken",length=100),max_bytes=10000)
            self.assertEqual(result["status"],"DOWNLOAD_HELD")
            self.assertTrue(result["cache_available"])
            self.assertEqual((root/"grants.csv").read_bytes(),DATA)
            self.assertFalse((root/"grants.csv.part").exists())
    def test_invalid_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            result=c.refresh(root,now=NOW,opener=lambda _:Response(b"<html>error</html>"),max_bytes=10000)
            self.assertEqual(result["status"],"DOWNLOAD_HELD")
            self.assertFalse((root/"grants.csv").exists())
    def test_daily_interval(self):
        with tempfile.TemporaryDirectory() as folder:
            c.refresh(folder,now=NOW,opener=lambda _:Response(DATA),max_bytes=10000)
            with patch.object(c,"open_source") as opener:
                self.assertEqual(c.refresh(folder,now=NOW,max_bytes=10000)["status"],"CHECK_INTERVAL_HOLD")
                opener.assert_not_called()
if __name__=="__main__":unittest.main()
