@echo off
setlocal
cd /d "%~dp0..\.."
call tools\start.cmd gguf 7863
exit /b %errorlevel%
