"""Kiểm tra đường khách trên loopback với dịch vụ mô phỏng, không mở Internet."""

import contextlib
from types import SimpleNamespace

import pytest
import requests

from tools import guest

ORIGIN = "https://" + "kiem-thu-nha-minh" + ".trycloudflare.com"


@pytest.fixture
def web():
    calls = []

    def api(fn, data, session):
        calls.append((fn, data, session))
        if fn == "send_turn":
            return {
                "text": "Máy giặt",
                "turn": "luot-" + str(len(calls)),
                "status": "answer",
            }
        return {"ok": True}

    panel = SimpleNamespace(markup="<div id='nha'>Hỏi Nhà Mình</div>", call=api)
    with guest.Gateway(panel) as gate:
        gate.publish(ORIGIN)
        with requests.Session() as s:
            s.trust_env = False

            def call(path="/", body=None, token=None, **overrides):
                headers = {"Host": ORIGIN[8:], "Origin": ORIGIN}
                if token:
                    headers["Cookie"] = guest.COOKIE + "=" + token
                headers.update(overrides)
                with contextlib.suppress(Exception):
                    s.cookies.clear()
                if body is None:
                    return s.get(gate.address + path, headers=headers, timeout=4)
                return s.post(
                    gate.address + path, json=body, headers=headers, timeout=4
                )

            yield gate, call, calls


def join(call, gate):
    r = call("/join", {"key": gate.key})
    assert r.status_code == 200 and r.json() == {"ok": True}
    cookie = r.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=Lax" in cookie
    return r.cookies[guest.COOKIE]


def test_chi_dung_duong_dan_day_du(web):
    gate, call, logs = web
    assert gate.address.startswith("http://127.0.0.1:")
    assert gate.invite == ORIGIN + "/#" + gate.key and len(gate.key) == 32
    before = call()
    assert before.ok and "Hỏi Nhà Mình" not in before.text
    assert gate.key not in before.text
    assert "no-store" in before.headers["Cache-Control"]
    assert "frame-ancestors 'none'" in before.headers["Content-Security-Policy"]
    assert call("/chat", {"text": "4C"}).status_code == 401
    assert call("/chat.js").status_code == 401
    assert call("/join", {"key": "x" * 32}).status_code == 403
    assert (
        call("/join", {"key": gate.key}, Origin="https://example.org").status_code
        == 403
    )
    assert call("/", Host="example.org").status_code in (400, 403, 421)
    token = join(call, gate)
    assert token != gate.key
    assert "Hỏi Nhà Mình" in call("/", token=token).text
    assert "Đang suy nghĩ" in call("/chat.js", token=token).text
    assert not logs


def test_khach_chi_duoc_goi_chat(web):
    gate, call, calls = web
    token = join(call, gate)
    for path in (
        "/config",
        "/gradio_api/component_server",
        "/v1/models",
        "/shutdown",
        "/.git/config",
        "/work/online.json",
        "/api",
        "/file",
        "/chat?name=index.html",
    ):
        assert call(path, token=token).status_code == 404
        assert call(path, {}, token).status_code == 404
    for invalid in (
        {"fn_name": "stop"},
        {"endpoint": "x"},
        {"text": ["x"]},
        {"action": "stop"},
        {"afterDanger": "false"},
    ):
        assert call("/chat", invalid, token).status_code == 400
    assert (
        call("/chat", {"text": "hi"}, token, Origin="https://example.org").status_code
        == 403
    )
    assert call("/forget", "all", token).status_code == 400
    assert not calls
    a = call("/chat", {"text": "LG CL"}, token).json()
    assert a["status"] == "answer" and calls[0][0:2] == ("send_turn", {"text": "LG CL"})
    other = join(call, gate)
    assert other != token
    assert (
        call("/chat", {"previous": a["turn"], "action": "no"}, other).json()["status"]
        == "expired"
    )
    assert call("/forget", [a["turn"]], other).ok
    assert len(calls) == 1
    assert call("/forget", [a["turn"]], token).ok
    assert calls[-1][:2] == ("forget_turns", [a["turn"]])
    assert (
        call("/chat", {"previous": a["turn"], "action": "no"}, token).json()["status"]
        == "expired"
    )


def test_gioi_han_va_thu_hoi(web):
    gate, call, calls = web
    token = join(call, gate)
    assert call("/chat", {"image": "a" * 5_800_000}, token).status_code == 413
    assert not calls
    for _ in range(25):
        r = call("/chat", {"text": "LG"}, token)
        if r.status_code == 429:
            break
    assert r.status_code == 429
    gate.revoke()
    assert call("/chat", {"text": "LG"}, token).status_code in (401, 403, 503)
    assert call("/join", {"key": gate.key}).status_code in (401, 403, 503)


def test_khong_xuat_link_den_dich_vu_la(web):
    gate, _, _ = web
    for origin in (
        "https://example.org",
        ORIGIN + ".example.org",
        ORIGIN + "/chat",
        "http://127.0.0.1",
        ORIGIN + "?key=a",
    ):
        with pytest.raises(ValueError):
            gate.publish(origin)


def test_tao_qr_chi_khi_dung_dia_chi_va_link_dung_phien(web):
    import base64

    import cv2
    import numpy as np

    from tools.desktop import code_image
    from tools.share import endpoint, tunnel_command

    gate, _, _ = web
    raw = base64.b64decode(code_image(gate.invite))
    im = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    assert cv2.QRCodeDetector().detectAndDecode(im)[0] == gate.invite
    assert endpoint("| " + ORIGIN + "   |") == ORIGIN
    for addr in [ORIGIN + ".example.org", ORIGIN.replace("https:", "http:")]:
        assert endpoint(addr) is None
    for link in [
        ORIGIN,
        ORIGIN + "/#x",
        gate.invite + "X",
        ORIGIN + ".example.org/#" + "x" * 32,
    ]:
        with pytest.raises(ValueError):
            code_image(link)
    for local in [
        "http://0.0.0.0:1111",
        "http://127.0.0.1:1234",
        "http://127.0.0.1:7861",
        "http://127.0.0.1:11434",
    ]:
        with pytest.raises(ValueError):
            tunnel_command("x", local)


def test_cac_che_do_chi_tao_mot_link(monkeypatch):
    from tools import share
    from tools.desktop import Desktop

    calls = []

    def mock(port, engine, cancelled, notice, progress):
        calls.append((port, engine))
        progress("Đang khởi tạo")
        notice(ORIGIN + "/#" + "x" * 32)
        cancelled.wait(timeout=4)

    monkeypatch.setattr(share, "host", mock)
    for name in ["none", "lmstudio", "gguf", "ollama"]:
        events = []
        d = Desktop(
            name, False, False, lambda k, log=events, **kw: log.append(k), guest=True
        )
        d.active = True
        d.command("guest")
        d.command("guest")
        for _ in range(100):
            if "online" in events:
                break
            import time

            time.sleep(0.01)
        d.command("disconnect")
        d.link.join(4)
        assert events[-1] == "offline"
        d.cleanup()
    assert [x[0] for x in calls] == [7860, 7861, 7863, 7862]
    with pytest.raises(ValueError):
        Desktop("lmstudio", False, True, guest=True)


def test_khong_de_luot_cu_che_canh_bao_moi(web):
    gate, call, calls = web
    owner = join(call, gate)
    other = join(call, gate)
    first = call("/chat", {"text": "LG CL"}, owner).json()
    # Tin "bốc khói" phải đến lớp cảnh báo, nhưng không mang theo lượt của người khác.
    data = {"action": "no", "text": "Máy bốc khói", "previous": first["turn"]}
    call("/chat", data, other)
    assert len(calls) == 2
    assert not calls[-1][1].get("previous") and "khói" in calls[-1][1]["text"]
    assert calls[-1][2] != calls[0][2]


@pytest.mark.parametrize("suffix", ["?zarsrc=30", "?utm_source=qr", "?fbclid=gialap"])
def test_mo_lien_ket_duoc_ung_dung_nhan_tin_them_tham_so(web, suffix):
    gate, call, calls = web
    invite = call("/" + suffix)
    assert invite.status_code == 200
    assert "invite.js" in invite.text and suffix not in invite.text
    assert call("/?key=" + gate.key).content == invite.content
    assert call("/chat" + suffix).status_code == 404
    assert call("/join" + suffix, {"key": gate.key}).status_code == 404
    token = join(call, gate)
    assert "Hỏi Nhà Mình" in call("/" + suffix, token=token).text
    assert not calls


def test_duong_microsoft_tam_chi_dung_dung_cong_khach():
    from tools import share
    from tools.desktop import code_image

    origin = "https://" + "nha-minh-test-55123" + ".sea.devtunnels.ms"
    line = "Hosting port 55123 at " + origin + "/"
    assert share.microsoft_endpoint(line, 55123) == origin
    assert share.microsoft_endpoint(line, 55124) is None
    assert share.microsoft_endpoint(origin + ".example.org", 55123) is None
    assert share.microsoft_endpoint(origin + "/admin", 55123) is None
    assert share.microsoft_endpoint(origin.replace("https:", "http:"), 55123) is None
    with guest.Gateway(SimpleNamespace(markup="<p>Chat</p>")) as gate:
        port = gate.server.server_port
        host = origin.replace("55123", str(port))
        gate.publish(host)
        assert gate.invite == host + "/#" + gate.key
        assert code_image(gate.invite)
        response = requests.get(
            gate.address + "/ready", headers={"Host": host[8:]}, timeout=2
        )
        assert response.status_code == 200 and response.text == gate.probe
    with (
        guest.Gateway(SimpleNamespace(markup="<p>Test</p>")) as gate,
        pytest.raises(ValueError),
    ):
        gate.publish(origin.replace("55123", "7861"))
    for url in (
        origin,
        origin + "/#abc",
        origin + "/" + "x" * 32,
        origin.replace("55123", "7861") + "/#" + "p" * 32,
    ):
        with pytest.raises(ValueError):
            code_image(url)


@pytest.mark.parametrize("fault", ["exit", "http", "checksum"])
def test_chuyen_duong_khi_mang_chan_nhung_khong_doi_link_da_cap(
    monkeypatch, tmp_path, fault
):
    import io
    import threading

    from tools import share
    from tools.guest import MICROSOFT

    dummy = SimpleNamespace(
        markup="Chat", settings={"external": False, "engine": "LM Studio"}
    )
    monkeypatch.setattr(share, "LocalWeb", lambda port: dummy)
    failed = ["cloudflared"] if fault == "exit" else []
    if fault == "exit":
        monkeypatch.setattr(share, "binary", lambda *args: "cloudflared")
    else:
        cli = tmp_path / "cloudflared.exe"
        monkeypatch.setattr(share, "HOME", tmp_path)
        monkeypatch.setattr(share, "CLI", cli)
        monkeypatch.setattr(
            share.requests,
            "get",
            lambda *args, **kw: contextlib.nullcontext(
                SimpleNamespace(status_code=503)
            ),
        )
        if fault == "checksum":
            cli.write_bytes(b"khong dung ban")
    monkeypatch.setattr(share.online, "binary", lambda: "devtunnel")
    monkeypatch.setattr(share.truststore, "inject_into_ssl", lambda: None)
    stop = threading.Event()
    cmds, notices, closed = [], [], []

    class Command:
        def __init__(self, cmd, **kw):
            cmds.append(cmd)
            self.process = self
            self.app = cmd[0]
            if self.app == "cloudflared":
                self.stdout = io.StringIO("")
            else:
                port = cmd[cmd.index("--port-number") + 1]
                self.stdout = io.StringIO(
                    "Hosting at https://"
                    + "nhaminh-thu-"
                    + port
                    + ".sea.devtunnels.ms/\n"
                )

        def poll(self):
            return 1 if self.app == "cloudflared" else None

        def stop(self):
            closed.append(self.app)

    def show(url):
        assert closed == failed
        notices.append(url)
        stop.set()

    monkeypatch.setattr(share, "OwnedProcess", Command)
    monkeypatch.setattr(share, "verify", lambda g: bool(g.origin))
    if fault == "checksum":
        with pytest.raises(RuntimeError, match="xác thực"):
            share.host(7861, "LM Studio", stop, show, lambda s: None)
        assert not cmds and not notices
        return
    share.host(7861, "LM Studio", stop, show, lambda s: None)
    assert closed == [*failed, "devtunnel"]
    assert len(notices) == 1
    origin, key = notices[0].split("/#")
    match = MICROSOFT.fullmatch(origin)
    assert match and len(key) == 32
    command = cmds[-1]
    assert command[1:2] == ["host"] and command[2].startswith("-")
    assert command.count("--port-number") == 1
    assert command[command.index("--port-number") + 1] == match["port"]
    assert "--allow-anonymous" in command and command.count("unchanged") == 2
    assert key not in " ".join(command) and "7861" not in command
