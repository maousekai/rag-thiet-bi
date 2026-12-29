"""Điều khiển web từ NhaMinh.exe bằng pipe riêng, không cung cấp API tắt qua mạng."""

import argparse
import base64
import contextlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time

import requests

from src.base import ROOT
from src.providers import NAMES
from tools import lmstudio, online, share
from tools.check_web import LocalWeb
from tools.guest import INVITATION
from tools.process import OwnedProcess

PORTS = {"none": 7860, "lmstudio": 7861, "ollama": 7862, "gguf": 7863}
OUTPUT = sys.stdout
PRINT_LOCK = threading.Lock()


def compatible(mode, remote):
    if mode not in PORTS or (remote and mode != "lmstudio"):
        raise ValueError("Chỉ dùng trực tuyến với LM Studio.")
    return PORTS[mode]


def event(kind, **data):
    with PRINT_LOCK:
        print(
            json.dumps({"kind": kind, **data}, ensure_ascii=True),
            file=OUTPUT,
            flush=True,
        )


def qr_modules():
    import cv2
    import numpy as np
    import qrcode

    return cv2, np, qrcode


def code_image(url):
    if not INVITATION.fullmatch(url) and not re.fullmatch(
        r"https://[a-z0-9-]+-7861\.[a-z0-9]+\.devtunnels\.ms/", url
    ):
        raise ValueError("Chỉ tạo mã QR của đường dẫn web riêng.")
    cv2, np, qrcode = qr_modules()
    # Mỗi ô có bốn điểm ảnh trên bảng điều khiển và tám khi phóng to.
    # Đổi mặt nạ nếu camera mô phỏng không đọc lại đủ cả phần sau dấu #.
    detector = cv2.QRCodeDetector()
    for mask in (None, 0, 1, 2, 3, 4, 5, 6, 7):
        qr = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            border=4,
            box_size=8,
            mask_pattern=mask,
        )
        qr.add_data(url, optimize=0)
        cells = np.where(qr.get_matrix(), 0, 255).astype(np.uint8)
        regular = np.repeat(np.repeat(cells, 4, axis=0), 4, axis=1)
        large = np.repeat(np.repeat(regular, 2, axis=0), 2, axis=1)
        try:
            if any(
                detector.detectAndDecode(img)[0] != url
                for img in (regular, cv2.GaussianBlur(regular, (5, 5), 1.1), large)
            ):
                continue
            ok, data = cv2.imencode(".png", large)
            if ok:
                return base64.b64encode(data.tobytes()).decode("ascii")
        except cv2.error:
            continue
    raise ValueError("Chưa kiểm tra được mã QR. Hãy dùng Sao chép link.")


class Cancelled(Exception):
    """Đã nhận yêu cầu dừng từ ứng dụng."""


def available_port(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def explain(mode):
    if mode == "lmstudio":
        return "Kiểm tra LM Studio, bản Qwen3-VL-4B và cổng 1234. Có thể dùng chế độ OCR trước."
    if mode == "ollama":
        return "Hãy mở Ollama và kiểm tra xem đã có qwen3-vl:4b trên máy hay chưa."
    if mode == "gguf":
        return "Chưa nạp được Qwen trực tiếp. Kiểm tra Vulkan, bộ nhớ và kết nối tải mô hình."
    return "Chưa mở được web. Hãy thử lại với tìm kiếm nâng cao đã tắt."


class Desktop:
    def __init__(self, mode, dense, remote, send=event, *, guest=False):
        if guest and remote:
            raise ValueError("Chỉ có thể bật một kiểu chia sẻ tại một thời điểm.")
        self.guest = guest
        self.port = compatible(mode, remote)
        self.mode = mode
        self.dense = dense
        self.remote = remote
        self.send = send
        self.stop = threading.Event()
        self.link_stop = threading.Event()
        self.link = None
        self.web = None
        self.owned = {}
        self.active = False
        self.previous_model = os.environ.get("RAG_MODEL")

    def command(self, cmd):
        if cmd == "stop":
            self.stop.set()
            self.link_stop.set()
        elif cmd == "disconnect":
            self.link_stop.set()
        elif cmd == "guest":
            self.start_link(guest=True)
        elif (
            cmd in {"connect", "login"}
            and self.mode == "lmstudio"
            and self.active
            and not self.stop.is_set()
        ):
            self.start_link(sign_in=cmd == "login")

    def listen(self, stream):
        try:
            for s in stream:
                self.command(s.strip().lstrip("\ufeff"))
                if self.stop.is_set():
                    return
        finally:
            self.command("stop")

    def check(self):
        if self.stop.is_set():
            raise Cancelled()

    def note(self, text):
        self.check()
        self.send("progress", text=text)

    def prepare_data(self):
        if self.dense:
            from tools import download_lite

            self.note("Kiểm tra BGE-M3. Lần đầu tải khoảng 587 MB.")
            try:
                download_lite.main(progress=self.note)
            except (requests.RequestException, ValueError, OSError, RuntimeError):
                raise RuntimeError(
                    "Không tải được BGE-M3. Kiểm tra mạng hoặc bỏ chọn tìm kiếm nâng cao."
                ) from None
            self.check()
            from tools import download_scene

            try:
                download_scene.prepare(progress=self.note)
            except (requests.RequestException, ValueError, OSError, RuntimeError):
                self.note(
                    "Chưa tải được bộ nhận diện toàn máy. Bạn vẫn có thể tra mã hoặc gửi ảnh cận cảnh."
                )
            self.check()
        if self.mode == "gguf":
            import truststore

            from tools.download_qwen import FILES, FOLDER, fetch

            self.note("Chuẩn bị Qwen trực tiếp. Lần đầu tải khoảng 3 GB.")
            FOLDER.mkdir(parents=True, exist_ok=True)
            truststore.inject_into_ssl()
            for url in FILES:
                self.check()
                fetch(url, self.note)

    def load_provider(self):
        if self.mode == "lmstudio":
            self.note("Đang kết nối LM Studio và nạp Qwen3-VL-4B…")
            try:
                lmstudio.ensure(
                    install=True,
                    identifier="nha-minh-" + secrets.token_hex(5),
                    notify=self.owned.__setitem__,
                    progress=self.note,
                )
            except RuntimeError as error:
                if "Hãy cài và mở LM Studio" in str(error):
                    raise RuntimeError(
                        "Cần cài và mở LM Studio lần đầu. Bạn cũng có thể chọn Gọn nhẹ hoặc Qwen trực tiếp."
                    ) from None
                raise RuntimeError(explain(self.mode)) from None
            except (ValueError, OSError, subprocess.SubprocessError):
                raise RuntimeError(explain(self.mode)) from None
        elif self.mode == "ollama":
            self.note("Đang kiểm tra Ollama trên máy…")
        self.check()

    def launch(self):
        if not available_port(self.port):
            raise RuntimeError(
                f"Cổng {self.port} đang được dùng. Hãy đóng phiên cũ hoặc chọn một chế độ khác."
            )
        self.prepare_data()
        self.load_provider()
        self.note("Đang mở web và chuẩn bị chỉ mục tra cứu…")
        env = dict(
            os.environ,
            RAG_LLM=self.mode,
            RAG_PORT=str(self.port),
            RAG_INDEX="lite" if self.dense else "bm25",
            RAG_VIEW="chat",
            ANONYMIZED_TELEMETRY="False",
            PYTHONUTF8="1",
            GRADIO_ANALYTICS_ENABLED="False",
        )
        env.setdefault("RAG_GPU_LAYERS", "9")
        for field in ("RAG_API_URL", "RAG_API_KEY"):
            env.pop(field, None)
        self.web = OwnedProcess(
            [sys.executable, "-X", "utf8", "-u", "-m", "src.app"],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        start = time.monotonic()
        next_update = start + 25
        while not self.stop.wait(0.4):
            if self.web.process.poll() is not None:
                raise RuntimeError(explain(self.mode))
            if time.monotonic() - start > 1000:
                raise RuntimeError("Web khởi động quá lâu. Hãy thử chế độ OCR trước.")
            if time.monotonic() > next_update:
                self.note("Đang chuẩn bị chỉ mục. Lần đầu có thể mất vài phút.")
                next_update = time.monotonic() + 25
            try:
                app = LocalWeb(self.port)
            except (requests.RequestException, ValueError, KeyError, TypeError):
                continue
            if app.settings["engine"] != NAMES[self.mode] or app.settings["external"]:
                raise RuntimeError("Cổng web không khớp chế độ vừa chọn.")
            self.check()
            self.active = True
            self.send(
                "local",
                url=app.url,
                engine=app.settings["engine"],
                search=app.settings["search"],
            )
            if self.remote or self.guest:
                self.start_link(guest=self.guest)
            break
        while not self.stop.wait(0.5):
            if self.web.process.poll() is not None:
                raise RuntimeError(
                    "Máy chủ web đã ngừng. Chọn Chạy lại để khởi động lại hệ thống."
                )

    def linked(self, url):
        if self.link_stop.is_set():
            return
        try:
            image = code_image(url)
        except (ImportError, OSError, RuntimeError, ValueError):
            image = ""
        if not self.link_stop.is_set():
            self.send("online", url=url, qr=image)

    def start_link(self, sign_in=False, guest=False):
        if (
            self.stop.is_set()
            or not self.active
            or (self.mode != "lmstudio" and not guest)
        ):
            return
        if self.link and self.link.is_alive():
            if self.link_stop.is_set():
                self.link.join(timeout=0.5)
            if self.link.is_alive():
                return
        self.link_stop.clear()
        self.send(
            "connecting",
            text="Hoàn tất đăng nhập Microsoft trên trình duyệt…" if sign_in else "",
        )
        self.link = threading.Thread(
            target=self.run_link, args=(sign_in, guest), daemon=True
        )
        self.link.start()

    def run_link(self, sign_in, guest):
        message = ""
        login = "no"
        try:
            if guest:
                share.host(
                    self.port,
                    NAMES[self.mode],
                    self.link_stop,
                    self.linked,
                    lambda info: self.send("connecting", text=info),
                )
                return
            if sign_in:
                online.sign_in(self.link_stop)
            if not self.link_stop.is_set():
                online.host(cancelled=self.link_stop, notice=self.linked)
        except online.LoginNeeded as e:
            message = str(e)
            login = "yes"
        except RuntimeError as e:
            message = str(e)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            message = (
                share.MISSING
                if guest
                else "Chưa kết nối được Microsoft Dev Tunnels. Web trên máy vẫn sử dụng được."
            )
        finally:
            self.send(
                "offline",
                text=message if not self.link_stop.is_set() else "",
                login=login,
            )

    def release_provider(self):
        if not self.owned:
            return
        try:
            active = lmstudio.cli("ps", as_json=True)
            name = self.owned.get("model")
            target = (
                next((x for x in active if x.get("identifier") == name), None)
                if name
                else None
            )
            if (
                target
                and not target.get("queued")
                and str(target.get("status", "")).lower() == "idle"
            ):
                lmstudio.cli("unload", name)
            if "server" in self.owned:
                server = lmstudio.cli("server", "status", as_json=True)
                if (
                    server.get("running")
                    and server.get("port") == self.owned["server"]
                    and not lmstudio.cli("ps", as_json=True)
                ):
                    lmstudio.cli("server", "stop")
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError):
            self.send(
                "warning",
                text="Đã tắt web. Mô hình có thể vẫn còn trong RAM của LM Studio.",
            )
        self.owned.clear()

    def cleanup(self):
        self.active = False
        self.stop.set()
        self.link_stop.set()
        if self.link:
            self.link.join(timeout=3)
        if self.web:
            self.web.stop()
            self.web = None
        self.release_provider()
        if self.previous_model is None:
            os.environ.pop("RAG_MODEL", None)
        else:
            os.environ["RAG_MODEL"] = self.previous_model


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=PORTS)
    p.add_argument("--dense", action="store_true")
    sharing = p.add_mutually_exclusive_group()
    sharing.add_argument("--online", action="store_true")
    sharing.add_argument("--guest", action="store_true")
    args = p.parse_args()
    controller = Desktop(args.mode, args.dense, args.online, guest=args.guest)
    if os.name == "nt":
        # Trên Windows, nạp NumPy lần đầu trong lúc đọc pipe stdin có thể đợi
        # đến lệnh tiếp theo. Chuẩn bị bộ tạo QR trước khi nhận lệnh ở cả hai chế độ.
        qr_modules()
    threading.Thread(target=controller.listen, args=(sys.stdin,), daemon=True).start()
    try:
        controller.launch()
    except Cancelled:
        controller.stop.set()
    except RuntimeError as error:
        if not controller.stop.is_set():
            event("error", text=str(error))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        if not controller.stop.is_set():
            event("error", text=explain(args.mode))
    finally:
        controller.cleanup()
        event("stopped")


if __name__ == "__main__":
    # Kênh điều khiển chỉ chứa sự kiện đã định nghĩa, không chuyển log của nhà cung cấp sang ứng dụng.
    with open(os.devnull, "w") as null, contextlib.redirect_stdout(null):
        main()
