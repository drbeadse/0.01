@echo off
chcp 65001 >nul
rem Starts the bot automatically when you log in to Windows (minimized window). No administrator rights needed.
set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BTC_Bot_Live.cmd"
> "%S%" echo @echo off
>> "%S%" echo start "BTC_Bot_Live" /min cmd /c ""%~dp0START_WINDOWS.cmd" /quiet"
if exist "%S%" (echo Autostart installed: the bot will start each time you log in.) else (echo Could not write to the Startup folder.)
echo To remove it, run REMOVE_AUTOSTART.cmd.
echo Tip: Settings - System - Power - Sleep: Never (when plugged in), so the computer does not sleep at night.
pause
