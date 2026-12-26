@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
rem V0.11 (FB-18): go back to the version before the last upgrade of THIS folder (UPGRADE.cmd kept it aside and backed up the state first).
rem Run this file from the bot folder itself. The running bot is asked to stop; state, keys and settings stay as they are.
rem   ROLLBACK.cmd --with-state   also puts back the state from before the upgrade (the current one is kept aside) and turns real money off.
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
  echo Python was not found, so nothing was changed. This file runs in the folder the bot runs from ^(the one that has a runtime folder^).
  pause >nul
  exit /b 1
)
rem V0.11 (FB-18 fix round): after a rollback the program in place is the older one; one without --rollback is not asked (it would fail).
findstr /c:"--rollback" "%HERE%app\upgrade.py" >nul 2>nul
if errorlevel 1 (
  echo The program in this folder is the version from before the upgrade and has no rollback ^(the rollback already ran^).
  echo To upgrade again, run UPGRADE.cmd in the new version's folder.
  pause
  exit /b 2
)
"%PY%" -I "%HERE%app\upgrade.py" --rollback %*
echo.
pause
