"""Cấp một liên kết khách mới. Tiến trình đường hầm chỉ biết cổng web giới hạn."""

import hashlib
import os
import queue
import re
import subprocess
import threading
import time

import requests
import truststore

from src.base import ROOT
from tools import online
from tools.check_web import LocalWeb
from tools.guest import CLOUDFLARE, MICROSOFT, Gateway
from tools.process import OwnedProcess

VERSION = "2026.12.2"
URL = f"https://github.com/cloudflare/cloudflared/releases/download/{VERSION}/cloudflared-windows-amd64.exe"
EXPECTED = "6957105acaf646bd45a85f651057bde93738a7124dc41d6324f8abfe530a7264"
HOME = ROOT / "work" / "cloudflared"
CLI = HOME / f"cloudflared-{VERSION}.exe"
MISSING = "Chưa mở được link khách. Kiểm tra Internet rồi thử bật lại. Chat trên máy vẫn dùng được."


def checked(file):
    with file.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest() == EXPECTED


def binary(stop, progress):
    HOME.mkdir(exist_ok=True, parents=True)
    if CLI.is_file():
        if CLI.is_symlink() or not checked(CLI):
            raise RuntimeError(
                "Không xác thực được cloudflared. Kiểm tra bộ kết nối trong thư mục work."
            )
        return CLI
    progress("Đang tải bộ kết nối Cloudflare đã ghim phiên bản · 56 MB…")
    temp = CLI.with_suffix(".part")
    with requests.get(URL, stream=True, timeout=(10, 45)) as result:
        if result.status_code != 200:
            raise RuntimeError(
                "Chưa tải được bộ kết nối link khách. Hãy kiểm tra mạng."
            )
        with temp.open("wb") as dest:
            for chunk in result.iter_content(1024**2):
                if stop.is_set():
                    return None
                dest.write(chunk)
                if dest.tell() > 60_000_000:
                    raise RuntimeError("Kích thước tệp tải về không khớp.")
    if not checked(temp):
        raise RuntimeError("Tệp kết nối khác bản chính thức. Đã dừng để kiểm tra.")
    temp.replace(CLI)
    return CLI


def tunnel_command(cli, address):
    if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", address):
        raise ValueError("Cần địa chỉ máy chủ khách cục bộ.")
    if int(address.rpartition(":")[2]) in {1234, 7860, 7861, 7862, 7863, 11434}:
        raise ValueError("Không chia sẻ trực tiếp máy chủ mô hình hoặc Gradio.")
    return [
        str(cli),
        "tunnel",
        "--no-autoupdate",
        "--url",
        address,
        "--protocol",
        "auto",
        "--metrics",
        "127.0.0.1:0",
        "--no-chunked-encoding",
    ]


def endpoint(line):
    # Chỉ đọc địa chỉ từ thông báo của Cloudflare, không lưu nhật ký đường hầm.
    match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com(?=[\s/|]|$)", line)
    if match and CLOUDFLARE.fullmatch(match[0]):
        return match[0]
    return None


def microsoft_endpoint(line, port):
    # Tên miền buộc trùng với cổng động do Gateway giữ. Bỏ qua URL quản trị.
    found = re.search(r"(?<!\S)" + MICROSOFT.pattern + r"(?=/?(?:[\s,|]|$))", line)
    if found and int(found["port"]) == port:
        return found[0]
    return None


def verify(gate):
    try:
        with requests.get(
            gate.origin + "/ready", timeout=(3, 5), allow_redirects=False, stream=True
        ) as response:
            return (
                response.status_code == 200
                and response.raw.read(80, decode_content=True) == gate.probe.encode()
            )
    except requests.RequestException:
        return False


def microsoft_command(exe, port):
    # Tạo tunnel tạm, không truyền tên hay sửa quyền của đường dẫn riêng tư.
    if not 10000 <= port <= 65535 or port == 11434:
        raise ValueError("Cần cổng khách được cấp tự động.")
    return [
        str(exe),
        "host",
        "--description",
        "NhaMinh - phien khach",
        "--port-number",
        str(port),
        "--protocol",
        "http",
        "--allow-anonymous",
        "--host-header",
        "unchanged",
        "--origin-header",
        "unchanged",
        # Microsoft thu hồi định danh nếu mất kết nối và không còn hoạt động.
        "--expiration",
        "1h",
    ]


class Unavailable(RuntimeError):
    """Chưa cấp link. Có thể thử bộ kết nối khác."""


def publish(gate, cli, stop, notice, progress, *, microsoft=False, fallback=False):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(
            ("TUNNEL_", "CLOUDFLARE_", "CF_", "DEVTUNNEL_", "RAG_", "LM_API_")
        )
    }
    locations = queue.SimpleQueue()
    registered = threading.Event()
    port = gate.server.server_port
    if microsoft:
        progress("Đang mở link khách qua Microsoft…")
        cmd = microsoft_command(cli, port)
    else:
        progress("Đang cấp link khách qua Cloudflare…")
        cmd = tunnel_command(cli, gate.address)
    tunnel = OwnedProcess(
        cmd,
        cwd=ROOT if microsoft else HOME,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    proc = tunnel.process

    def handle():
        for line in proc.stdout:
            if "Registered tunnel connection" in line:
                registered.set()
            if u := (microsoft_endpoint(line, port) if microsoft else endpoint(line)):
                locations.put(u)

    read = threading.Thread(target=handle, daemon=True)
    read.start()
    try:
        # Đặt hạn chờ cấp link. Một phiên đang dùng không tự đổi địa chỉ.
        start = time.monotonic()
        limit = 65 if microsoft else (55 if fallback else 155)
        while not stop.is_set():
            elapsed = time.monotonic() - start
            if (
                proc.poll() is not None
                or elapsed > limit
                or (fallback and not registered.is_set() and elapsed > 23)
            ):
                raise Unavailable(MISSING)
            if not gate.origin:
                try:
                    gate.publish(locations.get(timeout=0.25))
                except queue.Empty:
                    continue
                progress("Đang kiểm tra kết nối từ Internet…")
                if not microsoft:
                    # Tránh để trình phân giải lưu kết quả DNS khi miền còn quá mới.
                    for _ in range(55):
                        if (
                            registered.wait(0.25)
                            or stop.is_set()
                            or proc.poll() is not None
                        ):
                            break
                    if stop.wait(6):
                        return
            if verify(gate):
                if not stop.is_set():
                    notice(gate.invite)
                break
            stop.wait(1)
        while not stop.wait(0.4):
            if proc.poll() is not None:
                raise RuntimeError("Kết nối khách đã ngắt. Bật lại để lấy link mới.")
    finally:
        gate.revoke()
        tunnel.stop()
        read.join(timeout=1)


def host(port, engine, cancelled, notice, progress):
    if cancelled.is_set():
        return
    if port not in {7860, 7861, 7862, 7863}:
        raise ValueError("Cổng ứng dụng không đúng.")
    panel = LocalWeb(port)
    if panel.settings["external"] or panel.settings["engine"] != engine:
        raise RuntimeError("Chỉ cấp link cho bản chat trên máy vừa mở.")
    truststore.inject_into_ssl()
    try:
        backup = online.binary()
    except RuntimeError:
        backup = None
    try:
        cli = binary(cancelled, progress)
        if cancelled.is_set() or cli is None:
            return
        with Gateway(panel) as gate:
            publish(gate, cli, cancelled, notice, progress, fallback=bool(backup))
            return
    except (Unavailable, requests.RequestException, OSError):
        if not backup:
            raise
    if not cancelled.is_set():
        # Đường đầu đã đóng. Tạo cổng khác cùng với khóa mới cho kết nối dự phòng.
        with Gateway(panel) as gate:
            publish(gate, backup, cancelled, notice, progress, microsoft=True)
