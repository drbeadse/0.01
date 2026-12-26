@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PY=%~dp0runtime\python\python.exe"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
if not exist "%PY%" (
  echo Python is not here yet. Run START_WINDOWS.cmd once first: it downloads a private copy of Python.
  pause
  exit /b 1
)
echo Running the package's tests (local mock servers only: no internet, no keys, no real orders). This takes an hour or more; the bot can go on running meanwhile.
"%PY%" app\checkrun.py
if errorlevel 1 (
  echo.
  echo Some checks failed. Send the text above, or the file app\test_results.json, so it can be fixed.
) else (
  echo.
  echo All checks passed. The Ready page in the bot shows the result.
)
pause
