@echo off
setlocal
cd /d "%~dp0"
set "OUT=%USERPROFILE%\Desktop\WINDSOR_OPEN_DATA_RESEARCH"
if not "%~1"=="" set "OUT=%~1"
python -c "import requests; from zoneinfo import ZoneInfo; ZoneInfo('America/Toronto')"
if errorlevel 1 exit /b 1
python gta_windsor_open_data_pilot.py --output "%OUT%"
if errorlevel 1 exit /b 1
python gta_windsor_property_join_diagnostic.py --input "%OUT%\WINDSOR_OPEN_DATA_RESEARCH.json" --output "%OUT%"
if errorlevel 1 exit /b 1
echo Internal review only: "%OUT%\WINDSOR_ADDRESS_REVIEW_ONLY.json"
echo Candidate addresses require independent verification. No production publication.
exit /b 0
