@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
set "PYTHONUTF8=1"
set "P=.venv-app\Scripts\python.exe"
set "RAG_LLM=%~1"
set "RAG_PORT=%~2"
set "RAG_VIEW=chat"
set "REQ=requirements-app.txt"
if "%RAG_LLM%"=="gguf" set "REQ=requirements-gguf.txt"
if not exist "%P%" goto install
"%P%" -c "import os; from importlib.metadata import version; assert version('gradio')=='6.17.3'; assert all(version(s) for s in ['rank-bm25','chromadb','rapidocr-onnxruntime','psutil','truststore']); assert os.getenv('RAG_LLM')!='gguf' or version('llama-cpp-python')=='0.3.38'" 2>nul
if not errorlevel 1 goto open
:install
call tools\install.cmd "%REQ%" || goto fail
:open
if "%RAG_LLM%"=="gguf" (
    if not defined RAG_GPU_LAYERS set RAG_GPU_LAYERS=9
    echo Dang kiem tra Qwen3-VL. Lan dau tai gan 3 GB.
    "%P%" tools\download_qwen.py || goto fail
)
"%P%" -m tools.launch %~3
if errorlevel 1 goto fail
exit /b 0
:fail
echo Khong the mo ung dung. Doc thong bao phia tren va muc Xu ly su co trong README.md.
pause
exit /b 1
