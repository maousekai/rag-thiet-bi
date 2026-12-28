@echo off
setlocal
cd /d "%~dp0..\.."
call tools\start.cmd ollama 7862
exit /b %errorlevel%
