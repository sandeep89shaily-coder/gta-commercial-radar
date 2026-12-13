@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 exit /b 3
where py >nul 2>nul
if errorlevel 1 (
  set "PY_CMD=python"
) else (
  set "PY_CMD=py -3"
)
if not defined SEC_USER_AGENT (
  echo Set SEC_USER_AGENT to ComIntel plus a monitored real contact email before running.
  exit /b 3
)
if "%~1"=="" (
  echo Usage: RUN_CORPORATE_SEC_REVIEW.bat "absolute review results directory" [--pilot]
  echo Default scans ALL ticker candidates; --pilot selects six issuer identities for first live access validation.
  exit /b 3
)
if not "%~2"=="" if /I not "%~2"=="--pilot" exit /b 3
%PY_CMD% gta_corporate_intelligence_collector.py --self-test
if errorlevel 1 exit /b 3
%PY_CMD% -m unittest discover -s tests -p "test_corporate*.py"
if errorlevel 1 exit /b 3
if /I "%~2"=="--pilot" (
  %PY_CMD% gta_corporate_intelligence_collector.py --results "%~1" --days 30 --tickers IAG FFMGF MINE ELBM DNN MUX
) else (
  %PY_CMD% gta_corporate_intelligence_collector.py --results "%~1" --days 30 --watchlist corporate_intelligence_watchlist.csv
)
set "COLLECT_RC=%ERRORLEVEL%"
echo Collector returned %COLLECT_RC%. Inspect GTA_RADAR_CORPORATE_STATUS.json for gaps or access holds.
echo No daily activation, website publication, or paid service has been performed.
exit /b %COLLECT_RC%
