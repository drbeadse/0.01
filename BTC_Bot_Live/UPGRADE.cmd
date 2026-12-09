@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
rem 8.0: upgrade an earlier install IN PLACE (recommended). Run this file from the NEW version's folder.
rem Keeps state, data, learn, secrets (keys) and config.json of the old folder; the old program files are kept in app_before_<version>.
cd /d "%~dp0"
set "HERE=%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set "PY="
if exist "%HERE%runtime\python\python.exe" set "PY=%HERE%runtime\python\python.exe"
if not defined PY for /d %%D in ("%HERE%..\*") do if not defined PY if exist "%%~fD\runtime\python\python.exe" set "PY=%%~fD\runtime\python\python.exe"
if not defined PY for /d %%D in ("%HERE%..\*") do if not defined PY if exist "%%~fD\BTC_Bot_Live\runtime\python\python.exe" set "PY=%%~fD\BTC_Bot_Live\runtime\python\python.exe"
if not defined PY for /d %%D in ("%HERE%..\..\*") do if not defined PY if exist "%%~fD\BTC_Bot_Live\runtime\python\python.exe" set "PY=%%~fD\BTC_Bot_Live\runtime\python\python.exe"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python was not found. Run START_WINDOWS.cmd in this folder once ^(it downloads a private Python^), close it, then run this file again.
  pause >nul
  exit /b 1
)
"%PY%" -I "%HERE%app\upgrade.py" %*
echo.
pause
