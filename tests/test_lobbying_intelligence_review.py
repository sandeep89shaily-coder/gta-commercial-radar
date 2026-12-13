import csv,datetime as dt,json,tempfile,unittest
from pathlib import Path
import gta_lobbying_intelligence_review as l

class LobbyingReviewTest(unittest.TestCase):
    def test_corporate_only_and_privacy(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"watch.csv").write_text("organization_candidate\nExample Manufacturing Ltd\n",encoding="utf-8")
            fields=["registration_id","organization_name","event_date","event_type","subject_text","person_name"]
            rows=[
              ["123","Example Manufacturing Ltd","2026-12-01","REGISTRATION","industrial expansion and government funding","Private Person"],
              ["123","Example Manufacturing Ltd","2026-12-01","REGISTRATION","mining project","Private Person"],
              ["124","Other Ltd","2026-12-01","REGISTRATION","industrial expansion","Private Person"],
              ["125","Example Manufacturing Ltd","2020-12-01","REGISTRATION","industrial expansion","Private Person"],
              ["126","Example Manufacturing Ltd","2026-12-01","REGISTRATION","general taxation","Private Person"],
            ]
            with (root/"input.csv").open("w",encoding="utf-8",newline="") as f:
                w=csv.writer(f);w.writerow(fields);w.writerows(rows)
            status=l.run(root/"input.csv",root/"watch.csv",root/"review",today=dt.date(2026,12,13))
            self.assertEqual(status["candidate_count"],1)
            raw=(root/"review/GTA_RADAR_LOBBYING_REVIEW.json").read_text()
            self.assertNotIn("Private Person",raw)
            item=json.loads(raw)["records"][0]
            self.assertEqual(item["topics"],["CAPITAL_INVESTMENT","MINING_DEVELOPMENT","PUBLIC_FUNDING"])
            self.assertFalse(item["investment_verified"])
            self.assertFalse(item["publication"])
if __name__=="__main__":unittest.main()
