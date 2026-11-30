@echo off
setlocal
cd /d "%~dp0"
set "OUT=%USERPROFILE%\Desktop\ALBERTA_PILOT_RESULTS"
if not "%~1"=="" set "OUT=%~1"
echo Alberta pilot - no website publication or AI calls
python -c "import requests; from zoneinfo import ZoneInfo; ZoneInfo('America/Edmonton')"
if errorlevel 1 (
 echo Missing Python dependencies. Install requests and tzdata in the existing Radar Python environment.
 exit /b 1
)
python gta_alberta_municipal_pilot.py --output "%OUT%"
set "MUNICIPAL=%ERRORLEVEL%"
python gta_alberta_csv_diagnostic.py --output "%OUT%"
set "CSV=%ERRORLEVEL%"
python gta_alberta_major_projects.py --output "%OUT%"
set "MAJOR=%ERRORLEVEL%"
python gta_alberta_research_queue.py --output "%OUT%"
set "QUEUE=%ERRORLEVEL%"
python gta_alberta_county_gp_pilot.py --output "%OUT%\COUNTY_GP"
set "COUNTY=%ERRORLEVEL%"
echo Municipal collector exit code: %MUNICIPAL%
echo CSV diagnostic exit code: %CSV%
echo Major projects exit code: %MAJOR%
echo Research queue exit code: %QUEUE%
echo County Grande Prairie research exit code: %COUNTY%
echo County records remain in a separate date-verification queue.
echo Results: "%OUT%"
if not "%MUNICIPAL%"=="0" exit /b 1
if not "%CSV%"=="0" exit /b 1
if not "%MAJOR%"=="0" exit /b 1
if not "%QUEUE%"=="0" exit /b 1
if not "%COUNTY%"=="0" exit /b 1
exit /b 0
