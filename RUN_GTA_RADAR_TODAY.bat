@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 (
 echo ERROR: Cannot access the GTA Radar code folder.
 pause
 exit /b 3
)
title GTA Commercial Radar - TODAY Manual Integrated Run
echo.
echo =============================================================
echo  GTA RADAR - ONE MANUAL FULL RUN TODAY
echo =============================================================
echo 1. Fast-forward installed CODE to verified GitHub main (only if safe).
echo 2. Run all ORIGINAL 16 municipal collectors ONCE.
echo 3. Run the 8 additional regional municipal source lanes.
echo 4. JOIN 16 + 8 into one 24-city project master, coverage and research Top 10.
echo 5. Run industrial, activation, facility, Toronto and council research.
echo 6. Check public tenders, funding, utility milestones and the lifecycle watchlist.
echo 7. Run Ontario expansion research and report access holds for 20 additional cities.
echo 8. Run local Qwen research and optional Tavily search, then archive all results.
echo Default: local Qwen; DeepSeek paid research requires --paid-ai.
echo Tavily uses TAVILY_API_KEY if configured. --no-paid-ai disables all external paid AI/search.
echo.
where py >nul 2>nul
if not errorlevel 1 (
 set "PY_CMD=py -3"
) else (
 set "PY_CMD=python"
)
rem %%~dp0 ends with a backslash: a trailing slash before a closing quote
rem can escape that quote when Python parses the Windows command line.
rem After cd /d, %%CD%% is the resolved code directory without a trailing slash.
set "CODE_DIR=%CD%"
rem Owner-approved free review lanes; preserve explicit operator overrides.
if not defined COMINTEL_CORPORATE_ENABLE set "COMINTEL_CORPORATE_ENABLE=1"
if not defined COMINTEL_FREE_SOURCES_ENABLE set "COMINTEL_FREE_SOURCES_ENABLE=1"
if not defined COMINTEL_FEDERAL_NEWS_ENABLE set "COMINTEL_FEDERAL_NEWS_ENABLE=1"
if not defined COMINTEL_IAAC_LIVE_ENABLE set "COMINTEL_IAAC_LIVE_ENABLE=1"
if not defined COMINTEL_GRANTS_AUTO_DOWNLOAD set "COMINTEL_GRANTS_AUTO_DOWNLOAD=1"
if not defined SEC_USER_AGENT set "SEC_USER_AGENT=ComIntel info@comintel.ca"
set "COMINTEL_DESKTOP_DEFAULTS=1"

echo Checking local code and GitHub main without touching your database...
rem Parse this whole block before the updater can replace the running batch file.
rem Exit from inside the block so cmd never resumes reading the new file mid-run.
(
 %PY_CMD% "%CODE_DIR%\desktop_update.py" --code-dir "%CODE_DIR%"
 if errorlevel 1 (
  echo.
  echo STOP: Code verification failed. Collection did not start.
  echo Check Git, network access and any dirty or diverged tracked code.
  if /I not "%~1"=="--unattended" pause
  exit /b 3
 )
 echo.
 echo Running integrated collection and bounded research pilots...
 %PY_CMD% "%CODE_DIR%\gta_monday_full_run.py" %*
 call set "CODE=%%ERRORLEVEL%%"
 echo.
 echo Reports: existing new data\GTA_RADAR_RESULTS\MONDAY_FULL_RADAR
 echo Dated evidence ZIP: existing new data\GTA_RADAR_EXPORTS
 echo Read MONDAY_FULL_RADAR_STATUS.json for FAILED/PASSED stages.
 if /I not "%~1"=="--unattended" pause
 call exit /b %%CODE%%
)
