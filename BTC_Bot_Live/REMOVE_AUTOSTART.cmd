@echo off
chcp 65001 >nul
set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BTC_Bot_Live.cmd"
if exist "%S%" (del "%S%" & echo Autostart removed.) else (echo Autostart was not installed.)
pause
