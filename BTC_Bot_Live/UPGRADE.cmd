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
if not defined PY for /d %%D in ("%HERE%..\..\*") do if not defined PY if exist "%%~fD\runtime\python\python.exe" set "PY=%%~fD\runtime\python\python.exe"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python was not found, so nothing was changed. The other way: close the old bot's window, then run START_WINDOWS.cmd in THIS folder.
  echo It downloads a private Python and goes on from the old folder by itself: state, keys and settings move here. UPGRADE.cmd is not needed then.
  pause >nul
  exit /b 1
)
"%PY%" -I "%HERE%app\upgrade.py" %*
echo.
pause
