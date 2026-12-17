@echo off
rem Opens the bot's page on the port it uses (8765, or the one it moved to if another program holds 8765).
set "P=8765"
if exist "%~dp0state\port.txt" set /p P=<"%~dp0state\port.txt"
start "" "http://127.0.0.1:%P%/"
