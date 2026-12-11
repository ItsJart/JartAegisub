@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 build.py %*
goto finish
:python
python build.py %*
:finish
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Build failed. See the messages above.
pause
exit /b %rc%
