"""Cổng web dành riêng cho khách. Không chuyển tiếp đường dẫn tùy ý sang Gradio."""

import json
import re
import secrets
import threading
import time
from collections import OrderedDict, deque
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

from src.base import ROOT

WEB = ROOT / "src/web"
COOKIE = "__Host-NhaMinh"
HOST_RULE = r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]\.trycloudflare\.com"
MS_HOST_RULE = (
    r"[a-z0-9][a-z0-9-]{2,55}[a-z0-9]-(?P<port>(?!11434\.)[1-6][0-9]{4})"
    r"\.[a-z0-9]{2,12}\.devtunnels\.ms"
)
CLOUDFLARE = re.compile("https://" + HOST_RULE)
MICROSOFT = re.compile("https://" + MS_HOST_RULE)
DOMAIN = re.compile(r"https://(?:" + HOST_RULE + "|" + MS_HOST_RULE + ")")
INVITATION = re.compile(DOMAIN.pattern + r"/#[a-zA-Z0-9_-]{32}")
TOKEN = re.compile(r"[a-zA-Z0-9_-]{32}")
MAX_PACKET = 5_700_000
PUBLIC = {"/invite.css", "/invite.js", "/logo.svg"}
PROTECTED = {"/chat.css", "/guest.js", "/chat.js"}
ACTIONS = {"lookup", "pages", "photo", "sample", "confirm", "yes", "no", "blink"}
LIMITS = {
    "action": 20,
    "text": 1200,
    "brand": 40,
    "appliance": 20,
    "model": 60,
    "codes": 100,
    "previous": 80,
    "effort": 16,
    "image": 5_600_000,
}


def valid(data):
    if type(data) is not dict or data.get("action", "lookup") not in tuple(ACTIONS):
        return False
    for name, value in data.items():
        if name == "afterDanger":
            if type(value) is not bool:
                return False
        elif (
            name not in LIMITS
            or not isinstance(value, str)
            or len(value) > LIMITS[name]
        ):
            return False
    return True


def chat_page(panel):
    # Chỉ dùng mẫu ứng dụng của chính phiên này, không chứa lịch sử hoặc khóa.
    return (
        """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Nhà Mình · Trợ lý thiết bị</title><link rel="icon" href="/logo.svg">
<link rel="stylesheet" href="/chat.css"><script defer src="/guest.js"></script>
<script defer src="/chat.js"></script></head><body><div id="chat-host">"""
        + panel.markup
        + """</div></body></html>"""
    ).encode("utf8")


class Budget:
    def __init__(self, limit):
        self.times = deque()
        self.limit = limit

    def take(self):
        now = time.monotonic()
        while self.times and self.times[0] <= now - 60:
            self.times.popleft()
        if len(self.times) >= self.limit:
            return False
        self.times.append(now)
        return True


class Visitor:
    def __init__(self):
        self.tag = secrets.token_hex(16)
        self.turns = deque(maxlen=160)
        self.budget = Budget(20)
        self.busy = False


class Gateway:
    """Một địa chỉ ngẫu nhiên, một khóa mời. Tất cả chỉ tồn tại trong RAM của phiên chia sẻ."""

    def __init__(self, panel):
        self.panel = panel
        self.key = secrets.token_urlsafe(24)
        self.probe = secrets.token_hex(12)
        self.origin = None
        self.members = OrderedDict()
        self.lock = threading.RLock()
        self.slots = threading.BoundedSemaphore(4)
        self.requests = Budget(60)
        self.joins = Budget(80)
        self.closed = False
        self.files = {p: (WEB / p[1:]).read_bytes() for p in PUBLIC | PROTECTED}
        # Giới hạn tên hàm như screen hoặc confirm trong giao diện, tránh đè API trình duyệt.
        self.files["/chat.js"] = b"(()=>{\n" + self.files["/chat.js"] + b"\n})();"
        self.landing = (WEB / "invite.html").read_bytes()
        self.chat = chat_page(panel)

    def publish(self, origin):
        address = DOMAIN.fullmatch(origin)
        if not address or (
            address["port"] and address["port"] != self.address.rpartition(":")[2]
        ):
            raise ValueError("Tên miền chia sẻ không hợp lệ.")
        with self.lock:
            if self.closed or self.origin:
                raise RuntimeError("Phiên chia sẻ này không thể đổi địa chỉ.")
            self.origin = origin

    @property
    def invite(self):
        if self.closed or not self.origin:
            raise RuntimeError("Chưa có liên kết.")
        return self.origin + "/#" + self.key

    def revoke(self):
        with self.lock:
            self.closed = True
            self.members.clear()
            self.key = ""

    def join(self, data):
        with self.lock:
            if self.closed:
                return 503, None
            if not self.joins.take():
                return 429, None
            if not isinstance(data, dict) or set(data) != {"key"}:
                return 403, None
            key = data["key"]
            if (
                not isinstance(key, str)
                or not TOKEN.fullmatch(key)
                or not secrets.compare_digest(key, self.key)
            ):
                return 403, None
            token = secrets.token_urlsafe(24)
            if len(self.members) >= 128:
                self.members.popitem(last=False)
            self.members[token] = Visitor()
            return 200, token

    def visitor(self, raw):
        if len(raw) > 8192:
            return None
        cookies = SimpleCookie()
        try:
            cookies.load(raw)
        except CookieError:
            return None
        if COOKIE not in cookies:
            return None
        token = cookies[COOKIE].value
        with self.lock:
            member = self.members.get(token)
            if member:
                self.members.move_to_end(token)
            return member

    def execute(self, path, data, visitor):
        chat = path == "/chat"
        if chat:
            if not valid(data):
                return 400, {}
        elif (
            not isinstance(data, list)
            or len(data) > 160
            or any(not isinstance(s, str) or len(s) > 80 for s in data)
        ):
            return 400, {}
        with self.lock:
            if self.closed:
                return 503, {}
            if chat:
                previous = data.get("previous", "")
                if previous and previous not in visitor.turns:
                    # Không nối qua cookie. Vẫn chuyển tin nhắn mới đến bước dừng khẩn cấp.
                    if not any(
                        data.get(k)
                        for k in ("text", "codes", "model", "afterDanger", "image")
                    ):
                        return 200, {
                            "text": "Lượt cũ đã hết hạn. Hãy gửi lại câu hỏi hoặc ảnh.",
                            "status": "expired",
                            "turn": "",
                        }
                    data = {k: v for k, v in data.items() if k != "previous"}
            else:
                data = [k for k in set(data) if k in visitor.turns]
                if not data:
                    return 200, {"ok": True}
            if visitor.busy or not visitor.budget.take() or not self.requests.take():
                return 429, {}
            visitor.busy = True
        if not self.slots.acquire(blocking=False):
            with self.lock:
                visitor.busy = False
            return 429, {}
        try:
            result = self.panel.call(
                "send_turn" if chat else "forget_turns", data, visitor.tag
            )
            with self.lock:
                if self.closed:
                    return 503, {}
                if not isinstance(result, dict):
                    return 502, {}
                if chat and result.get("turn"):
                    visitor.turns.append(result["turn"])
                if not chat:
                    for k in data:
                        if k in visitor.turns:
                            visitor.turns.remove(k)
            return 200, result
        except (OSError, ValueError, RuntimeError, requests.RequestException):
            return 502, {}
        finally:
            with self.lock:
                visitor.busy = False
            self.slots.release()

    def __enter__(self):
        self.server = Server(("127.0.0.1", 0), Handler)
        self.server.gate = self
        self.address = "http://127.0.0.1:" + str(self.server.server_port)
        self.worker = threading.Thread(
            target=self.server.serve_forever, args=(0.1,), daemon=True
        )
        self.worker.start()
        return self

    def __exit__(self, *args):
        self.revoke()
        self.server.shutdown()
        self.server.server_close()
        self.worker.join(timeout=2)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False
    request_queue_size = 24

    def __init__(self, *args):
        self.pool = threading.BoundedSemaphore(24)
        super().__init__(*args)

    def handle_error(self, request, client_address):
        # Không ghi cookie, đường dẫn hoặc nội dung của khách.
        return

    def process_request(self, request, client_address):
        if not self.pool.acquire(blocking=False):
            self.shutdown_request(request)
            return
        request.settimeout(14)
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.pool.release()
            raise

    def process_request_thread(self, *args):
        try:
            super().process_request_thread(*args)
        finally:
            self.pool.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "NhaMinh"
    sys_version = ""
    protocol_version = "HTTP/1.0"
    # Gửi chung tiêu đề và nội dung ngắn trước khi đóng kết nối, kể cả
    # khi từ chối ảnh vượt dung lượng trên Windows.
    wbufsize = 16_384

    def log_message(self, *args):
        return

    def send_blob(self, code, body=b"", kind="text/plain; charset=utf-8", cookie=None):
        self.close_connection = True
        # Trên Windows, đóng socket khi còn dữ liệu chờ đọc có thể làm mất mã lỗi.
        # Bỏ qua từng khối, có hạn thời gian và kích thước, không giữ nội dung.
        left = getattr(self, "unread", 0)
        if 0 < left <= 8_000_000:
            deadline = time.monotonic() + 2
            try:
                self.connection.settimeout(1)
                while left and time.monotonic() < deadline:
                    buf = self.rfile.read(min(65536, left))
                    if not buf:
                        break
                    left -= len(buf)
            except OSError:
                pass
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'none'",
        )
        if cookie:
            self.send_header(
                "Set-Cookie",
                f"{COOKIE}={cookie}; Path=/; Secure; HttpOnly; SameSite=Lax",
            )
        if code == 429:
            self.send_header("Retry-After", "15")
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def packet(self, code, data=None, cookie=None):
        self.send_blob(
            code,
            json.dumps(data or {}, ensure_ascii=True).encode("ascii"),
            "application/json; charset=utf-8",
            cookie,
        )

    def authorized_host(self):
        g = self.server.gate
        if g.closed or not g.origin:
            self.send_blob(503)
            return False
        if self.headers.get_all("Host") != [g.origin[8:]]:
            self.send_blob(421)
            return False
        return True

    def do_GET(self):
        if not self.authorized_host():
            return
        g = self.server.gate
        if self.path == "/ready":
            return self.send_blob(200, g.probe.encode())
        # Một số trình nhắn tin thêm tham số trước dấu #. Chỉ bỏ qua ở trang gốc.
        if self.path.startswith("/?"):
            self.path = "/"
        if self.path not in PUBLIC | PROTECTED | {"/"}:
            return self.send_blob(404)
        visitor = g.visitor(self.headers.get("Cookie", ""))
        if self.path == "/":
            return self.send_blob(
                200, g.chat if visitor else g.landing, "text/html; charset=utf-8"
            )
        if self.path in PROTECTED and not visitor:
            return self.send_blob(401)
        kind = {".css": "text/css", ".svg": "image/svg+xml", ".js": "text/javascript"}[
            self.path[self.path.rindex(".") :]
        ]
        return self.send_blob(200, g.files[self.path], kind + "; charset=utf-8")

    do_HEAD = do_GET

    def do_POST(self):
        declared = self.headers.get("Content-Length", "")
        self.unread = int(declared) if re.fullmatch(r"[0-9]{1,8}", declared) else 0
        if not self.authorized_host():
            return
        g = self.server.gate
        if self.path not in {"/join", "/chat", "/forget"}:
            return self.packet(404)
        if self.headers.get_all("Origin") != [g.origin]:
            return self.packet(403)
        if self.headers.get_content_type() != "application/json":
            return self.packet(415)
        visitor = g.visitor(self.headers.get("Cookie", ""))
        if self.path != "/join" and not visitor:
            return self.packet(401)
        lengths = self.headers.get_all("Content-Length", [])
        if (
            "Transfer-Encoding" in self.headers
            or len(lengths) != 1
            or not re.fullmatch("[0-9]{1,12}", lengths[0])
        ):
            return self.packet(411)
        size = int(lengths[0])
        maximum = {"/join": 128, "/chat": MAX_PACKET, "/forget": 20000}[self.path]
        if size > maximum:
            return self.packet(413)
        try:
            self.unread = 0
            raw = self.rfile.read(size)
            if len(raw) != size:
                return self.packet(400)
            data = json.loads(raw.decode("utf8"))
        except (ValueError, UnicodeError, RecursionError):
            return self.packet(400)
        if self.path == "/join":
            code, cookie = g.join(data)
            return self.packet(code, {"ok": bool(cookie)}, cookie)
        code, data = g.execute(self.path, data, visitor)
        return self.packet(code, data)
