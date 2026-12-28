"""Chuẩn bị Qwen3-VL bản cục bộ bằng CLI chính thức của LM Studio."""

import argparse
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from src.providers import choose_model
from tools.process import QUIET

REPO = "Qwen/Qwen3-VL-4B-Instruct-GGUF"


def locate():
    options = (
        [
            Path.home() / ".lmstudio/bin/lms.exe",
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Programs/LM Studio/resources/app/.webpack/lms.exe",
        ]
        if os.name == "nt"
        else []
    )
    for file in options:
        if file.is_file():
            return str(file)
    command = shutil.which("lms")
    if command:
        return command
    raise RuntimeError("Hãy cài và mở LM Studio lần đầu, sau đó mở lại ứng dụng.")


def cli(*args, as_json=False):
    cmd = [locate(), *args]
    if as_json:
        cmd.append("--json")
    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        creationflags=QUIET,
        encoding="utf-8",
        errors="replace",
        timeout=210,
        stdin=subprocess.DEVNULL,
    )
    if proc.returncode:
        raise RuntimeError(
            "LM Studio không hoàn thành lệnh lms "
            + args[0]
            + ". Mở LM Studio và kiểm tra bộ chạy llama.cpp."
        )
    if as_json:
        try:
            return json.loads(proc.stdout)
        except ValueError:
            raise RuntimeError(
                "Không đọc được phản hồi JSON từ lms. Hãy kiểm tra phiên bản LM Studio."
            ) from None
    return None


def server_status(progress=None):
    try:
        return cli("server", "status", as_json=True)
    except RuntimeError:
        # Chỉ mở bản LM Studio đã cài của người dùng. Không tự cài hay đổi cấu hình hệ thống.
        if os.name != "nt" or not progress:
            raise
        locate()
        app = Path(os.environ["LOCALAPPDATA"]) / "Programs/LM Studio/LM Studio.exe"
        if not app.is_file():
            raise
        try:
            daemon = cli("daemon", "status", as_json=True)
        except RuntimeError:
            daemon = {}
        if daemon.get("status") != "running":
            progress("Đang mở LM Studio trên máy…")
            subprocess.Popen(
                [str(app)],
                cwd=app.parent,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        for attempt in range(15):
            if attempt % 3 == 0:
                progress("Đợi LM Studio khởi động…")
            time.sleep(1)
            try:
                return cli("server", "status", as_json=True)
            except RuntimeError:
                continue
        raise RuntimeError(
            "Chưa kết nối được LM Studio. Mở ứng dụng và kiểm tra bộ chạy."
        )


def import_verified(progress=None):
    import truststore

    from tools.download_qwen import FILES, FOLDER, fetch

    truststore.inject_into_ssl()
    FOLDER.mkdir(exist_ok=True, parents=True)
    print("Kiểm tra và tải Qwen3-VL 4B Q4 nếu thiếu (khoảng 3 GB).", flush=True)
    for url in FILES:
        fetch(url, progress)
    if progress:
        progress("Đang đưa bản Qwen3-VL-4B đã kiểm tra vào LM Studio…")
    # --copy để giữ nguyên tệp nguồn. Nạp cả bộ chiếu trong cùng thư mục.
    for url in sorted(FILES, key=lambda u: "mmproj" not in u):
        f = FOLDER / url.split("/")[-1]
        cli("import", str(f), "--copy", "--user-repo", REPO, "--yes")


def available():
    return [
        item["modelKey"]
        for item in cli("ls", as_json=True)
        if item.get("type") != "embedding"
        and item.get("vision")
        and not item.get("deviceIdentifier")
    ]


def ensure(install=False, *, identifier="", notify=None, progress=None):
    port = int(os.getenv("RAG_PROVIDER_PORT", "1234"))
    if not 1 <= port <= 65535:
        raise ValueError("Cổng không hợp lệ.")
    server = server_status(progress)
    if server.get("running") and server.get("port") != port:
        raise RuntimeError(
            "Máy chủ LM Studio đang dùng cổng khác. Đặt RAG_PROVIDER_PORT theo cổng đã chọn."
        )
    requested = os.getenv("RAG_MODEL")
    running = cli("ps", as_json=True)
    loaded = [
        item["identifier"]
        for item in running
        if item.get("vision") and not item.get("deviceIdentifier")
    ]
    # Một phiên bị ngắt đột ngột có thể để lại mô hình dưới tên ngẫu nhiên.
    # Đối chiếu modelKey trước khi dùng lại. Phiên mới không nhận quyền dỡ bản này.
    if identifier and not requested:
        for item in running:
            alias = item.get("identifier", "")
            if (
                alias in loaded
                and re.fullmatch("nha-minh-[0-9a-f]{10}", alias)
                and item.get("modelKey") == "qwen3-vl-4b-instruct"
                and item.get("status") == "idle"
                and not item.get("queued")
            ):
                requested = alias
                break
    try:
        name = choose_model("lmstudio", loaded, requested)
    except RuntimeError:
        choices = available()
        if (
            not requested
            and install
            and not any(
                "qwen3" in m.lower() and "vl" in m.lower() and "4b" in m.lower()
                for m in choices
            )
        ):
            import_verified(progress)
            choices = available()
        name = choose_model("lmstudio", choices, requested)
        gpu = os.getenv("RAG_LM_GPU", "0.18")
        if gpu not in {"off", "max"} and not 0 <= float(gpu) <= 1:
            raise ValueError("RAG_LM_GPU phải là off, max hoặc số từ 0 đến 1.")
        if progress:
            progress("Đang nạp Qwen3-VL-4B vào LM Studio…")
        print("Đang nạp Qwen vào LM Studio. Vui lòng đợi.", flush=True)
        cli(
            "load",
            name,
            "--gpu",
            gpu,
            "--parallel",
            "1",
            "--context-length",
            "4096",
            *(["--identifier", identifier] if identifier else []),
            "--yes",
        )
        if identifier:
            name = identifier
            if notify:
                notify("model", name)
    if not server.get("running"):
        if progress:
            progress("Đang bật máy chủ mô hình trên máy này…")
        cli("server", "start", "--bind", "127.0.0.1", "--port", str(port))
        if notify:
            notify("server", port)
    os.environ["RAG_MODEL"] = name
    print(f"LM Studio sẵn sàng tại 127.0.0.1, cổng {port}.", flush=True)
    return name


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--install", action="store_true")
    try:
        ensure(p.parse_args().install)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error)) from None
