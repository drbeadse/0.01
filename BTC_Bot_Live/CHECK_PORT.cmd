@echo off
chcp 65001 >nul
set "P=8765"
if not "%~1"=="" set "P=%~1"
echo Programs listening on port %P%:
powershell -NoProfile -Command "$c=Get-NetTCPConnection -LocalPort %P% -State Listen -ErrorAction SilentlyContinue; if(-not $c){'  nothing'}; $c | ForEach-Object { $p=Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue; '  {0}  {1}  PID {2}' -f $_.LocalAddress, $(if($p){$p.ProcessName}else{'?'}), $_.OwningProcess }"
echo.
echo If the PID is 4 (System), a Windows web service holds the port. Its registered addresses:
netsh http show servicestate view=requestq | findstr /i ":%P%"
echo.
if exist "%~dp0state\port.txt" (set /p B=<"%~dp0state\port.txt") else (set "B=8765")
echo The bot's page: http://127.0.0.1:%B%
pause
