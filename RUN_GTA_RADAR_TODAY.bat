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
echo 7. Preserve dated ZIP and review reports.
echo Use --no-paid-ai for a public-source run with paid AI disabled.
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
echo Checking local code and GitHub main without touching your database...
%PY_CMD% "%CODE_DIR%\desktop_update.py" --code-dir "%CODE_DIR%"
if errorlevel 1 (
 echo.
 echo STOP: Code was NOT verified and no collection was started.
 echo Local code changes and existing data have not been overwritten.
 echo Check Git, network access and any dirty or diverged tracked code.
 if /I not "%~1"=="--unattended" pause
 exit /b 3
)
echo.
echo Running integrated collection and bounded research pilots...
%PY_CMD% "%CODE_DIR%\gta_monday_full_run.py" %*
set "CODE=%ERRORLEVEL%"
echo.
echo Reports: existing new data\GTA_RADAR_RESULTS\MONDAY_FULL_RADAR
echo Dated evidence ZIP: existing new data\GTA_RADAR_EXPORTS
echo Read MONDAY_FULL_RADAR_STATUS.json for FAILED/PASSED stages.
echo Council items: COUNCIL_INTELLIGENCE_REVIEW (missing original docs remain HOLD).
echo If an original source is blocked, it remains blocked; no invented lead.
if not "%CODE%"=="0" echo One or more stages or ZIP packaging failed. Review the logs.
if /I not "%~1"=="--unattended" pause
exit /b %CODE%
