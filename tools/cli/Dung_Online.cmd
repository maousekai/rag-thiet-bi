@echo off
setlocal
cd /d "%~dp0..\.."
if not exist ".venv-app\Scripts\python.exe" exit /b 1
".venv-app\Scripts\python.exe" -m tools.online --stop
exit /b %errorlevel%
