"""Offline regressions for the second Dec 14 desktop repair package."""
import csv
import datetime as dt
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from http.client import IncompleteRead

import gta_corporate_intelligence_collector as sec
import gta_free_dataset_cache as grants
import gta_lifecycle_public_review as lifecycle
import gta_free_source_daily as daily
import gta_industrial_fulltext_discovery as industrial
import os
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
NOW = dt.datetime(2026, 12, 14, tzinfo=dt.timezone.utc)
DATA = (",".join(sorted(grants.REQUIRED)) + "\n" +
        ",".join("x" for _ in grants.REQUIRED) + "\n").encode()

class ChunkedResponse(io.BytesIO):
    status = 200
    chunked = True
    headers = {"Transfer-Encoding": "chunked", "Content-Encoding": "identity"}
    def geturl(self):
        return grants.URL

class RemainingRecoveryTests(unittest.TestCase):
    def test_historical_identities_and_successor_coverage(self):
        review = sec.historical_issuer_review()
        self.assertEqual(len(review), 19)
        self.assertEqual(review["BLD"]["successor_ticker"], "QXO")
        self.assertEqual(review["REV"]["event_type"], "CHAPTER_11_REORGANIZATION_OLD_SHARES_CANCELLED")
        self.assertEqual(sec.resolve_issuer("AXL", {})["cik_str"], 1062231)
        self.assertEqual(sec.resolve_issuer("DCH", {})["cik_str"], 1062231)
        with self.assertRaises(ValueError):
            sec.resolve_issuer("AXL", {"AXL": {"cik_str": 12}})
        with (ROOT / "corporate_intelligence_watchlist.csv").open(encoding="utf-8-sig", newline="") as f:
            tickers = {r["ticker"] for r in csv.DictReader(f)}
        self.assertTrue(all(not r["successor_ticker"] or r["successor_ticker"] in tickers for r in review.values()))
        self.assertIn("WSP", tickers)

    def test_reused_old_ticker_is_not_confused_with_successor(self):
        def download(url, agent):
            if url.endswith("company_tickers.json"):
                return json.dumps({"1": {"ticker": "GATO", "cik_str": 123, "title": "Unrelated"},
                                   "2": {"ticker": "AG", "cik_str": 1308648, "title": "First Majestic"}}).encode()
            if url.endswith("CIK0001308648.json"):
                return json.dumps({"name": "First Majestic", "filings": {"recent": {"form": []}}}).encode()
            raise AssertionError("Unexpected issuer fetch")
        with tempfile.TemporaryDirectory() as td, patch.object(sec, "download", side_effect=download) as fetch:
            result = sec.run(Path(td), "test@example.com", ["GATO", "AG"], 30)
            status = json.loads((Path(td) / "GTA_RADAR_CORPORATE_STATUS.json").read_text())
            self.assertEqual(result, 0)
            self.assertEqual(status["historical_issuer_count"], 1)
            self.assertEqual(status["resolved_issuers"], 1)
            self.assertEqual(status["unresolved_tickers"], [])
            self.assertEqual(fetch.call_count, 2)

    def test_chunked_grants_transport(self):
        with tempfile.TemporaryDirectory() as td:
            result = grants.refresh(td, now=NOW, opener=lambda _: ChunkedResponse(DATA), max_bytes=10000)
            self.assertEqual(result["status"], "DOWNLOADED_SCHEMA_HEADER_VALIDATED")
            self.assertEqual(result["transfer_basis"], "HTTP_CHUNKED_FRAMING")
            self.assertEqual(result["structural_rows_checked"], 1)
            self.assertEqual((Path(td) / "grants.csv").read_bytes(), DATA)

    def test_chunked_grants_bad_row_preserves_baseline(self):
        with tempfile.TemporaryDirectory() as td:
            grants.refresh(td, now=NOW, opener=lambda _: ChunkedResponse(DATA), max_bytes=10000)
            result = grants.refresh(td, now=NOW + dt.timedelta(days=8),
                                    opener=lambda _: ChunkedResponse(DATA + b"bad\n"), max_bytes=10000)
            self.assertEqual(result["status"], "DOWNLOAD_HELD")
            self.assertEqual(result["error_reason"], "SCHEMA_ROW_WIDTH_MISMATCH")
            self.assertTrue(result["cache_available"])
            self.assertEqual((Path(td) / "grants.csv").read_bytes(), DATA)

    def test_incomplete_chunked_grants_held(self):
        class Interrupted(ChunkedResponse):
            def read(self, n):
                raise IncompleteRead(b"partial")
        with tempfile.TemporaryDirectory() as td:
            result = grants.refresh(td, now=NOW, opener=lambda _: Interrupted(DATA), max_bytes=10000)
            self.assertEqual(result["error_reason"], "INCOMPLETE_RESPONSE")
            self.assertFalse((Path(td) / "grants.csv").exists())

    def test_hicc_diagnostic_is_bounded_and_does_not_require_manual_log_hunt(self):
        env = {"COMINTEL_FREE_SOURCES_ENABLE": "1", "COMINTEL_IAAC_LIVE_ENABLE": "1"}
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, env, clear=True), patch.object(daily, "iaac_live", return_value={"status": "ALL_LAYERS_REVIEW_READY"}), patch.object(daily, "diagnose_official", return_value={"sources": {}, "publication": False}) as diagnostic:
            result = daily.run_daily(td, day=NOW.date())
            self.assertIn("hicc_schema_diagnostic", result["sources"])
            self.assertEqual(diagnostic.call_args.kwargs["source_names"], ("HICC_CSV", "HICC_FORECAST_CSV", "HICC_DICTIONARY"))
            self.assertFalse(result["lifecycle_updates_applied"])

    def test_industrial_timeout_retry_and_access_denial(self):
        with patch.object(industrial, "_fetch_once", side_effect=[URLError(TimeoutError()), b"ok"]) as fetch, patch.object(industrial.time, "sleep"):
            self.assertEqual(industrial._fetch("https://www.investontario.ca/press-room"), b"ok")
            self.assertEqual(fetch.call_count, 2)
        with patch.object(industrial, "_fetch_once", side_effect=HTTPError("https://www.investontario.ca/press-room", 403, "Forbidden", {}, None)) as fetch:
            with self.assertRaises(HTTPError):
                industrial._fetch("https://www.investontario.ca/press-room")
            self.assertEqual(fetch.call_count, 1)

    def test_actual_publication_review_without_private_baseline(self):
        # The CI checkout includes the actual released feed and evidence.
        # Exercise the same proof validation and master crosswalk as the desktop.
        payload = lifecycle.build_payload()
        self.assertGreater(payload["record_count"], 0)
        self.assertGreaterEqual(payload["registry_count"], 374)
        self.assertEqual(payload["qualification"], "INTERNAL_REVIEW_ONLY")

if __name__ == "__main__":
    unittest.main()
