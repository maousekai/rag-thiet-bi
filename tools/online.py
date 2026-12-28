"""Kiểm tra cấu hình trước khi phục vụ duy nhất web Nhà Mình qua Microsoft Dev Tunnels."""

import json
import os
import re
import shutil
import subprocess
import threading
import time
from ipaddress import ip_address
from pathlib import Path

import psutil

from src.base import ROOT
from tools.check_web import LocalWeb
from tools.process import QUIET, OwnedProcess

WORK = ROOT / "work"
CONFIG = WORK / "online.json"
STOP = WORK / "stop-online"
PORT = 7861
TITLE = "Nha Minh - tra thiet bi"


def binary():
    exe = shutil.which("devtunnel")
    if exe:
        return exe
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
        for p in root.glob(
            "Microsoft.devtunnel_Microsoft.Winget.Source_*/devtunnel.exe"
        ):
            if p.is_file():
                return str(p)
    raise RuntimeError("Cần cài Microsoft Dev Tunnels CLI. Xem docs/online.md.")


class LoginNeeded(RuntimeError):
    """CLI chưa thể xác minh truy cập với tài khoản hiện tại."""


def sign_in(cancelled):
    if cancelled.is_set():
        return
    # Chỉ mở luồng đăng nhập của Microsoft khi chủ máy bấm nút tương ứng.
    login = OwnedProcess(
        [binary(), "user", "login", "--use-browser-auth"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        limit = time.monotonic() + 240
        while not cancelled.wait(0.25):
            status = login.process.poll()
            if status == 0:
                return
            if status is not None or time.monotonic() > limit:
                raise LoginNeeded("Chưa hoàn tất đăng nhập Microsoft. Có thể thử lại.")
    finally:
        login.stop()


def query(*args):
    result = subprocess.run(
        [binary(), *args, "--json"],
        capture_output=True,
        creationflags=QUIET,
        encoding="utf-8",
        errors="replace",
        timeout=65,
        check=False,
        stdin=subprocess.DEVNULL,
    )
    if result.returncode:
        raise LoginNeeded(
            "Chưa xác nhận được đường dẫn riêng. Kiểm tra mạng hoặc đăng nhập lại tài khoản đã tạo đường dẫn."
        )
    try:
        return json.loads(result.stdout.lstrip("\ufeff"))
    except ValueError:
        raise RuntimeError("Không đọc được cấu hình từ Dev Tunnels CLI.") from None


def validated_id(data):
    ref = data.get("id", "")
    if data.get("port") != PORT or not re.fullmatch(
        r"[a-z0-9][a-z0-9-]{3,58}\.[a-z0-9]{2,12}", ref
    ):
        raise ValueError("Định danh tunnel hoặc cổng không hợp lệ.")
    return ref


def prepare(*, repair=True):
    WORK.mkdir(exist_ok=True)
    if CONFIG.exists():
        ref = validated_id(json.loads(CONFIG.read_text("utf-8-sig")))
    elif not repair:
        raise RuntimeError("Chưa cấu hình Dev Tunnels.")
    else:
        record = query("create", "--description", TITLE, "--expiration", "30d")[
            "tunnel"
        ]
        data = {"id": record["tunnelId"], "port": PORT}
        ref = validated_id(data)
        with CONFIG.open("x", encoding="utf8") as out:
            json.dump(data, out, indent=2)
    info = query("show", ref)["tunnel"]
    if info.get("description") != TITLE or info.get("tunnelId") != ref:
        raise RuntimeError("Đường dẫn không thuộc dự án này.")
    if query("access", "list", ref).get("accessControlEntries") != []:
        raise RuntimeError(
            "Đường dẫn có quy tắc chia sẻ bổ sung. Dừng để kiểm tra quyền."
        )
    ports = query("port", "list", ref)["ports"]
    if repair and ports == [] and not info.get("hostConnections", 0):
        # Lần trước có thể đã ngắt mạng sau khi cấp định danh, trước khi tạo cổng.
        query(
            "port",
            "create",
            ref,
            "-p",
            str(PORT),
            "--protocol",
            "http",
            "--request-timeout",
            "180",
        )
        ports = query("port", "list", ref)["ports"]
    if (
        len(ports) != 1
        or ports[0].get("portNumber") != PORT
        or ports[0].get("protocol") != "http"
    ):
        raise RuntimeError("Đường dẫn phải chỉ có cổng web 7861.")
    if query("access", "list", ref, "-p", str(PORT)).get("accessControlEntries") != []:
        raise RuntimeError(
            "Cổng web có quy tắc chia sẻ bổ sung. Dừng để kiểm tra quyền."
        )
    return ref, info.get("hostConnections", 0)


def require_local(connections, model_port):
    ports = {PORT, model_port}
    found = set()
    for c in connections:
        if c.status != psutil.CONN_LISTEN or c.laddr.port not in ports:
            continue
        if not ip_address(c.laddr.ip).is_loopback:
            raise RuntimeError(
                "Cổng web hoặc LM Studio đang nghe ngoài máy. Kiểm tra cấu hình máy chủ trước khi mở từ xa."
            )
        found.add(c.laddr.port)
    if len(ports) != 2 or ports != found:
        raise RuntimeError(
            "Chưa thấy cả hai máy chủ cục bộ. Kiểm tra cổng web và LM Studio."
        )


def verify_web():
    require_local(
        psutil.net_connections(kind="tcp"), int(os.getenv("RAG_PROVIDER_PORT", "1234"))
    )
    app = LocalWeb(PORT)
    if app.settings["engine"] != "LM Studio" or app.settings["external"]:
        raise RuntimeError("Cổng 7861 chưa chạy đúng bản web LM Studio cục bộ.")
    return app.url


def address(ref):
    name, region = ref.split(".")
    return f"https://{name}-{PORT}.{region}.devtunnels.ms/"


def host(*, cancelled=None, notice=None):
    cancelled = cancelled or threading.Event()
    if cancelled.is_set():
        return
    verify_web()
    if cancelled.is_set():
        return
    ref, live = prepare()
    if cancelled.is_set():
        return
    if live:
        if notice:
            raise RuntimeError(
                "Đã có kết nối riêng thuộc phiên khác. Ứng dụng không nhận quyền tắt phiên đó."
            )
        print(
            "Đã có phiên trên đường dẫn này. Kiểm tra bằng devtunnel show.",
            address(ref),
        )
        return
    verify_web()
    if STOP.exists():
        STOP.unlink()
    if cancelled.is_set():
        return
    owned = OwnedProcess(
        [binary(), "host", ref],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    child = owned.process
    ready = threading.Event()

    announced = threading.Lock()

    def show_address():
        with announced:
            if ready.is_set():
                return
            print(
                "Đã mở web riêng tư. Đăng nhập cùng tài khoản tại",
                address(ref),
                flush=True,
            )
            print("Dùng Ctrl+C hoặc tools/cli/Dung_Online.cmd để dừng.", flush=True)
            ready.set()
            if notice:
                notice(address(ref))

    def announce():
        # Chỉ hiện liên kết web, không ghi yêu cầu hoặc URL quản trị.
        for line in child.stdout:
            if address(ref).rstrip("/") in line:
                show_address()

    thread = threading.Thread(target=announce, daemon=True)
    thread.start()
    check_at = time.monotonic() + 8
    try:
        while not cancelled.is_set():
            try:
                code = child.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                if STOP.is_file():
                    STOP.unlink()
                    break
                if time.monotonic() < check_at:
                    continue
                check_at = time.monotonic() + 8
                verify_web()
                if (
                    not ready.is_set()
                    and query("show", ref)["tunnel"].get("hostConnections", 0) == 1
                ):
                    show_address()
                continue
            if code or not ready.is_set():
                raise RuntimeError(
                    "Phiên Dev Tunnels đã ngắt. Kiểm tra đăng nhập và mở lại."
                )
            break
    finally:
        owned.stop()
        thread.join(timeout=2)
        print("Đã đóng kết nối web từ xa.")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--stop", action="store_true")
    p.add_argument("--check", action="store_true")
    o = p.parse_args()
    try:
        if o.stop:
            WORK.mkdir(exist_ok=True)
            STOP.touch()
            print("Đã yêu cầu dừng. Chờ khoảng 8 giây để ngắt đường dẫn.")
        elif o.check:
            print(verify_web())
            if not CONFIG.exists():
                raise SystemExit("Chưa cấu hình Dev Tunnels.")
            print("Số phiên đang mở", prepare(repair=False)[1])
        else:
            host()
    except KeyboardInterrupt:
        print("Đã dừng.")
    except (
        OSError,
        ValueError,
        KeyError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as error:
        raise SystemExit(str(error)) from None
