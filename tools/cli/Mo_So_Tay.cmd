@echo off
setlocal
cd /d "%~dp0..\.."
call tools\start.cmd none 7860
exit /b %errorlevel%
