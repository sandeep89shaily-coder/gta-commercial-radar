@echo off
setlocal
cd /d "%~dp0"
set "OUT=%USERPROFILE%\Desktop\LONDON_OPEN_DATA_RESEARCH"
if not "%~1"=="" set "OUT=%~1"
python -c "import requests"
if errorlevel 1 exit /b 1
python gta_london_vacant_land_pilot.py --output "%OUT%"
if errorlevel 1 exit /b 1
echo Prioritized inventory research: "%OUT%\LONDON_VLI_PRIORITY_REVIEW.json"
echo These are land-inventory signals requiring project confirmation, not dated or buyer-ready leads.
exit /b 0
