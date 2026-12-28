@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
if not exist ".venv-app\Scripts\python.exe" (
    call tools\install.cmd requirements-app.txt || goto fail
)
".venv-app\Scripts\python.exe" tools\download_lite.py || goto fail
".venv-app\Scripts\python.exe" -m src.index --mode lite || goto fail
echo Da tao chi muc. Tat va khoi dong lai Nha Minh.
pause
exit /b 0
:fail
echo Khong tai duoc BGE. Van co the chay bang BM25.
pause
exit /b 1
