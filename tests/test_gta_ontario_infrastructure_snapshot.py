import csv
import datetime as dt
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from gta_ontario_infrastructure_reference import BASE, PACKAGE, RESOURCE, LICENCE, FIELDS, import_snapshot

class OntarioBuildsSnapshotTests(unittest.TestCase):
    def test_snapshot_provenance_and_separate_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"communities.csv"
            with path.open("w",encoding="utf-8",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=FIELDS)
                writer.writeheader()
                row={k:"" for k in FIELDS}
                row.update(Community="Fort Erie",Project="Example wastewater project",Status="In progress")
                writer.writerows([row,row,dict(row,Community="Port Colborne"),dict(row,Community="Toronto")])
            source=BASE+"/dataset/"+PACKAGE+"/resource/"+RESOURCE+"/download/ontbuilds-communities-20260612.csv"
            metadata=dict(authorized=True,licence_url=LICENCE,rights_evidence="Synthetic test fixture",
                          source_url=source,download_date="2026-12-01",snapshot=path.name,
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            manifest=root/"manifest.json"
            output=root/"results"
            output.mkdir()
            (output/"STATUS.json").write_text("prior live status")
            target=output/"AUTHORIZED_SNAPSHOT"
            def attempt(meta):
                manifest.write_text(json.dumps(meta),encoding="utf-8")
                return import_snapshot(manifest,target,today=dt.date(2026,12,1))
            report=attempt(metadata)
            self.assertEqual(report["source_rows"],4)
            self.assertEqual(report["reference_rows"],2)
            self.assertEqual(report["city_counts"]["Fort Erie"],1)
            self.assertEqual(report["city_counts"]["Port Colborne"],1)
            self.assertFalse(report["current_snapshot"])
            self.assertFalse(report["publication"])
            self.assertFalse(report["municipal_live_coverage"])
            self.assertEqual((output/"STATUS.json").read_text(),"prior live status")
            self.assertEqual(json.loads((target/"PROJECT_REFERENCE_ONLY.json").read_text())[0]["source_publication_date"],"")
            for change in (dict(authorized=False),dict(sha256="bad"),dict(source_url="https://example.com/data.csv"),
                           dict(snapshot="../outside.csv"),dict(download_date="2026-06-01"),dict(download_date="2026-12-02")):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    attempt(dict(metadata,**change))
            self.assertEqual(json.loads((target/"STATUS.json").read_text()),report)
