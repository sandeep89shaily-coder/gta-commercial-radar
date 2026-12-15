"""Regression tests for the stable launcher public-source opt-ins."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gta_free_source_daily as daily

ROOT = Path(__file__).resolve().parents[1]

class DesktopSourceDefaultsTests(unittest.TestCase):
    def test_launcher_defaults_preserve_explicit_overrides(self):
        launcher = (ROOT / "RUN_GTA_RADAR_TODAY.bat").read_text(encoding="utf-8")
        for name in ("COMINTEL_CORPORATE_ENABLE", "COMINTEL_FREE_SOURCES_ENABLE",
                     "COMINTEL_FEDERAL_NEWS_ENABLE", "COMINTEL_IAAC_LIVE_ENABLE",
                     "COMINTEL_GRANTS_AUTO_DOWNLOAD"):
            self.assertIn(f'if not defined {name} set "{name}=1"', launcher)
        self.assertIn('if not defined SEC_USER_AGENT', launcher)
        self.assertIn('set "COMINTEL_DESKTOP_DEFAULTS=1"', launcher)

    def test_cache_uses_actual_workspace_not_results(self):
        with tempfile.TemporaryDirectory() as folder:
            workspace = Path(folder) / "custom workspace"
            results = workspace / "GTA_RADAR_RESULTS"
            results.mkdir(parents=True)
            settings = {"COMINTEL_FREE_SOURCES_ENABLE": "1",
                        "COMINTEL_DESKTOP_DEFAULTS": "1",
                        "COMINTEL_GRANTS_AUTO_DOWNLOAD": "1"}
            with patch.dict(os.environ, settings, clear=True), \
                 patch.object(daily, "refresh_grants", return_value={"cache_available": False}) as refresh, \
                 patch.object(daily, "readiness", return_value={}):
                daily.run_daily(results, day=dt.date(2026, 12, 15))
            refresh.assert_called_once_with((workspace / "FEDERAL_GRANTS_CACHE").resolve())

    def test_explicit_cache_overrides_workspace_default(self):
        with tempfile.TemporaryDirectory() as folder:
            workspace = Path(folder)
            results = workspace / "GTA_RADAR_RESULTS"
            results.mkdir()
            cache = workspace / "custom cache"
            settings = {"COMINTEL_FREE_SOURCES_ENABLE": "1",
                        "COMINTEL_DESKTOP_DEFAULTS": "1",
                        "COMINTEL_GRANTS_AUTO_DOWNLOAD": "1",
                        "COMINTEL_GRANTS_CACHE": str(cache)}
            with patch.dict(os.environ, settings, clear=True), \
                 patch.object(daily, "refresh_grants", return_value={"cache_available": False}) as refresh, \
                 patch.object(daily, "readiness", return_value={}):
                daily.run_daily(results, day=dt.date(2026, 12, 15))
            refresh.assert_called_once_with(cache.resolve())

if __name__ == "__main__":
    unittest.main()
