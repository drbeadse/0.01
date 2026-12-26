@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "HERE=%~dp0"
set "PY=%HERE%runtime\python\python.exe"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
rem 9.9.3 (audit K12): one thread for the numeric libraries; on a busy PC their default made the daily plan 15 minutes late
set OMP_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set MKL_NUM_THREADS=1
set "BOT_HOME=%HERE:~0,-1%"
if exist "%PY%" goto deps
echo First run: downloading a private copy of Python (nothing is installed on Windows)...
if not exist runtime mkdir runtime
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; Invoke-WebRequest 'https://www.python.org/ftp/python/3.12.7/python-3.12.7-embed-amd64.zip' -OutFile 'runtime\py.zip'; Expand-Archive -Force 'runtime\py.zip' 'runtime\python'; Remove-Item 'runtime\py.zip'; (Get-Content 'runtime\python\python312._pth') -replace '#import site','import site' | Set-Content 'runtime\python\python312._pth'; Invoke-WebRequest 'https://bootstrap.pypa.io/get-pip.py' -OutFile 'runtime\get-pip.py'"
if errorlevel 1 goto fail
"%PY%" runtime\get-pip.py --no-warn-script-location
if errorlevel 1 goto fail
:deps
"%PY%" -c "import numba,sklearn,pandas,websockets" 2>nul
if not errorlevel 1 goto run
echo Installing components...
"%PY%" -m pip install --no-warn-script-location -r requirements.txt
if errorlevel 1 goto fail
:run
rem V0.06: the supervisor (Claude through the API) needs the official anthropic library; an install that already runs gets it once,
rem and the bot starts without it if this fails (no internet): the supervisor then shows that it is not installed
"%PY%" -c "import anthropic" 2>nul
if errorlevel 1 "%PY%" -m pip install --no-warn-script-location "anthropic==2.20.0"
rem the engine opens the browser itself once it has a port (8765, or the next free one if another program holds 8765)
set "BOT_OPEN=1"
if /i "%~1"=="/quiet" set "BOT_OPEN=0"
set /a RESTARTS=0
rem V0.06: the guardian, a small process of its own: if the engine stops deciding for 20 minutes it cancels the bot's resting buys
if exist "%HERE%runtime\python\pythonw.exe" start "" "%HERE%runtime\python\pythonw.exe" app\guardian.py
:loop
"%PY%" app\engine.py
set "CODE=%errorlevel%"
if "%CODE%"=="3" goto already
if "%CODE%"=="4" goto noport
if "%CODE%"=="5" goto restore
if "%CODE%"=="6" goto upgraded
if "%CODE%"=="7" goto frozen
if "%CODE%"=="8" goto elsewhere
set "BOT_OPEN=0"
set /a RESTARTS+=1
if not exist state mkdir state
echo %date% %time% engine exited with code %CODE%, restart %RESTARTS%>>state\restarts.log
echo.
echo The engine stopped (code %CODE%). Restarting in 20 seconds. Close this window to stop the bot.
timeout /t 20 /nobreak >nul
goto loop
:restore
echo.
echo Restoring from the backup. The bot starts again in a few seconds.
set "BOT_OPEN=0"
timeout /t 3 /nobreak >nul
goto loop
:upgraded
echo.
echo The bot was stopped for an upgrade (UPGRADE.cmd). Start it again from its folder when the upgrade says it is done.
rem V0.11: on one line: cmd reads this file line by line, and UPGRADE.cmd or ROLLBACK.cmd replaces it while this window waits
timeout /t 10 >nul & exit /b 0
:elsewhere
echo.
echo This folder was only used to upgrade the bot. The bot is in the folder named above: run START_WINDOWS.cmd there.
pause >nul
exit /b 0
:frozen
echo.
echo A frozen strategy file does not match its SHA256 signature (frozen\SHA256). The bot did not start and will not trade.
echo Extract the package ZIP again (replace the files) and start the bot again.
pause >nul
exit /b 1
:already
echo The bot is already running in another window. Its page was opened in the browser.
timeout /t 10 >nul & exit /b 0
:noport
echo.
echo No free port was found. Run CHECK_PORT.cmd to see which program holds port 8765.
pause >nul
exit /b 1
:fail
echo.
echo Setup failed. Check the internet connection and run this file again.
pause >nul
exit /b 1
