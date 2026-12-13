@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 exit /b 3
if "%~1"=="" (
  echo Usage: RUN_FREE_SOURCE_ACCEPTANCE.bat "absolute private results directory"
  exit /b 3
)
if not "%~2"=="" exit /b 3
where py >nul 2>nul
if errorlevel 1 (
  set "PY_CMD=python"
) else (
  set "PY_CMD=py -3"
)
%PY_CMD% gta_free_source_acceptance.py --results "%~1"
exit /b %ERRORLEVEL%
