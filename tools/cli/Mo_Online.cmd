@echo off
setlocal
cd /d "%~dp0..\.."
call tools\start.cmd lmstudio 7861 --online
exit /b %errorlevel%
