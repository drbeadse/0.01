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
echo The full history store (9.9.24): every one-minute candle, and the 28 time frames derived from it.
echo File: data\hist\btc.sqlite. The bot builds and updates it by itself; this window is for doing it by hand.
echo.
echo   1  build    read every minute file the bot keeps and build all 28 frames (the first run takes a few minutes)
echo   2  update   read only what is new
echo   3  verify   check every day's hash, rebuild the frames and compare bit for bit
echo   4  stats    what the store holds
echo   5  export   write all 28 frames as CSV.gz to data\hist\export (Parquet too when pyarrow is installed)
echo   6  basis    compare with the other sources in the store (Binance, CEX.IO bid and ask): report only
echo   7  fetch    download the full minute history from Bitstamp's public API (no keys; needs internet; resumable)
echo.
set "CMD=%~1"
if "%CMD%"=="" set /p CMD=Type a number or a word and press Enter: 
if "%CMD%"=="1" set CMD=build
if "%CMD%"=="2" set CMD=update
if "%CMD%"=="3" set CMD=verify
if "%CMD%"=="4" set CMD=stats
if "%CMD%"=="5" set CMD=export
if "%CMD%"=="6" set CMD=basis
if "%CMD%"=="7" set CMD=fetch
"%PY%" app\histstore.py %CMD% %2 %3 %4
if errorlevel 1 (
  echo.
  echo The command reported a problem. The text above says what; the page "היסטוריה מלאה" in the bot shows the same.
)
pause
