@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
set "PYTHONUTF8=1"
set "UV_SYSTEM_CERTS=true"
set "P=.venv-app\Scripts\python.exe"
if exist "%P%" goto packages
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -m venv .venv-app || exit /b 1
    goto packages
)
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 -m venv .venv-app && goto packages
)
where uv >nul 2>nul
if errorlevel 1 goto missing
uv venv .venv-app --python 3.12 || exit /b 1
:packages
where uv >nul 2>nul
if errorlevel 1 goto pip
uv pip install --link-mode copy --python "%P%" -r "%~1"
exit /b %errorlevel%
:pip
"%P%" -m pip install -r "%~1"
exit /b %errorlevel%
:missing
echo Can Python 3.12 x64 hoac uv. Xem README.md.
exit /b 1
