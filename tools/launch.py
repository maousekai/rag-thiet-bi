"""Bộ mở ứng dụng Windows. Không tự kích hoạt truy cập từ xa ở chế độ cục bộ."""

import argparse
import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from src.base import ROOT
from src.providers import NAMES
from tools.check_web import LocalWeb

os.chdir(ROOT)
os.environ.update(PYTHONUTF8="1", GRADIO_ANALYTICS_ENABLED="False")


def listening(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def show(url):
    for key in ("ProgramFiles(x86)", "ProgramFiles"):
        file = Path(os.getenv(key, "")) / "Microsoft/Edge/Application/msedge.exe"
        if file.is_file():
            subprocess.Popen([str(file), url])
            return
    webbrowser.open(url)


def start(backend, port, online=False, no_browser=False):
    if online and (backend != "lmstudio" or port != 7861):
        raise ValueError("Chỉ mở từ xa với web LM Studio ở cổng 7861.")
    process = None
    if not listening(port):
        if backend == "lmstudio":
            from tools.lmstudio import ensure

            ensure(install=True)
        if (
            not (ROOT / "work/lite/sentence_transformers_quantized.onnx").exists()
            and "RAG_INDEX" not in os.environ
        ):
            print(
                "Lần đầu chạy BM25. Có thể tải thêm BGE-M3 bằng tools/cli/Cai_BGE.cmd.",
                flush=True,
            )
        print(
            "Đang khởi động. Sau khi dùng, bấm Ctrl+C trong cửa sổ này để tắt ứng dụng.",
            flush=True,
        )
        process = subprocess.Popen([sys.executable, "-u", "-m", "src.app"])
    try:
        while process and process.poll() is None and not listening(port):
            time.sleep(0.6)
        if process and process.poll() is not None:
            raise RuntimeError("Ứng dụng chưa khởi động được.")
        app = LocalWeb(port)
        if app.settings["engine"] != NAMES[backend]:
            raise RuntimeError(
                f"Cổng {port} đang chạy bản khác, hãy đóng ứng dụng cũ trước."
            )
        if not no_browser:
            show(app.url)
        if online:
            from tools.online import host

            host()
        elif process:
            raise SystemExit(process.wait())
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=20)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        start(
            os.getenv("RAG_LLM", "none"),
            int(os.environ.get("RAG_PORT", "7860")),
            **vars(args),
        )
    except KeyboardInterrupt:
        print("Đã dừng.")
    except (
        OSError,
        RuntimeError,
        ValueError,
        KeyError,
        subprocess.TimeoutExpired,
    ) as error:
        raise SystemExit(str(error)) from None
