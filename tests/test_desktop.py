import os
import subprocess
import sys
import time

import pytest

from tools.desktop import Desktop, code_image, compatible
from tools.process import OwnedProcess


def test_chon_ban_chay():
    expected = {"lmstudio": 7861, "none": 7860, "ollama": 7862, "gguf": 7863}
    for mode, port in expected.items():
        assert compatible(mode, False) == port
        if mode != "lmstudio":
            with pytest.raises(ValueError):
                compatible(mode, True)
    with pytest.raises(ValueError):
        compatible("api", False)


def test_chi_qr_duong_dan_rieng():
    import base64

    import cv2
    import numpy as np

    from tools.online import address

    url = address("thu-noi-bo.asse")
    png = base64.b64decode(code_image(url))
    img = cv2.imdecode(np.frombuffer(png, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    assert text == url
    for bad in ("https://example.com/", "http://127.0.0.1:1234", url + "extra"):
        with pytest.raises(ValueError):
            code_image(bad)


def test_tat_cac_tien_trinh_con_cua_ung_dung(tmp_path):
    import psutil

    pid_file = tmp_path / "pid.txt"
    child = "import time; time.sleep(90)"
    code = (
        "import subprocess,sys,time,pathlib;"
        f"p=subprocess.Popen([sys.executable,'-c',{child!r}]);"
        f"pathlib.Path({str(pid_file)!r}).write_text(str(p.pid));time.sleep(90)"
    )
    task = OwnedProcess(
        [sys.executable, "-c", code],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(150):
            if pid_file.exists() and pid_file.stat().st_size:
                break
            time.sleep(0.03)
        child_id = int(pid_file.read_text())
        assert psutil.pid_exists(child_id)
    finally:
        task.stop()
    task.stop()
    assert task.process.poll() is not None
    for _ in range(80):
        if not psutil.pid_exists(child_id):
            break
        time.sleep(0.03)
    assert not psutil.pid_exists(child_id)


def test_khong_dong_may_chu_dang_chay(monkeypatch):
    from tools import lmstudio

    logs = []

    def cli(*cmd, **opts):
        logs.append(cmd)
        if cmd[0] == "ps":
            return [{"vision": True, "identifier": "qwen3-vl-4b-instruct"}]
        if cmd[:2] == ("server", "status"):
            return {"running": True, "port": 1234}
        raise AssertionError(cmd)

    monkeypatch.setattr(lmstudio, "cli", cli)
    monkeypatch.setenv("RAG_MODEL", "qwen3-vl-4b-instruct")
    d = Desktop("lmstudio", False, False, lambda *a, **kw: None)
    d.load_provider()
    d.cleanup()
    assert ("server", "stop") not in logs
    assert not any("unload" in x for x in logs)


def test_chi_thu_hoi_model_tu_nap(monkeypatch):
    from tools import lmstudio

    calls = []
    loaded = []

    def fake(*cmd, **opts):
        calls.append(cmd)
        if cmd[0] == "ps":
            return list(loaded)
        if cmd[0] == "ls":
            return [{"vision": True, "modelKey": "qwen3-vl-4b-instruct"}]
        if cmd[:2] == ("server", "status"):
            return {"running": True, "port": 1234}
        if cmd[0] == "load":
            loaded.append(
                {
                    "vision": True,
                    "identifier": cmd[cmd.index("--identifier") + 1],
                    "status": "idle",
                    "queued": False,
                }
            )
        if cmd[0] == "unload":
            assert cmd[1] == loaded[0]["identifier"]
            loaded.clear()

    monkeypatch.setattr(lmstudio, "cli", fake)
    monkeypatch.delenv("RAG_MODEL", raising=False)
    d = Desktop("lmstudio", False, False, lambda *a, **k: None)
    d.load_provider()
    assert loaded and os.environ["RAG_MODEL"].startswith("nha-minh-")
    d.cleanup()
    assert not loaded and ("server", "stop") not in calls
    assert not any("--all" in x for x in calls)


def test_vien_dieu_khien_chi_cho_phep_lenh_cuc_bo():
    d = Desktop("none", False, False, lambda *a, **k: None)
    assert not d.stop.is_set()
    d.command("del")
    assert not d.stop.is_set()
    d.command("stop")
    assert d.stop.is_set()


def test_dung_khi_dang_tai_khong_tao_web(monkeypatch):
    from tools import download_lite
    from tools.desktop import Cancelled

    sent = []
    d = Desktop("lmstudio", True, True, lambda *args, **kw: sent.append(args[0]))
    monkeypatch.setattr(download_lite, "main", lambda **kwargs: d.command("stop"))
    with pytest.raises(Cancelled):
        d.prepare_data()
    d.cleanup()
    assert d.web is None and d.link is None and "local" not in sent


def test_khong_cong_bo_online_sau_khi_tat(monkeypatch):
    d = Desktop("lmstudio", False, True, lambda *a, **k: pytest.fail("Đã dừng"))
    d.command("stop")
    d.start_link()
    assert d.link is None


def test_thu_hoi_may_chu_moi_chi_khi_ranh(monkeypatch):
    from tools import lmstudio

    calls = []
    active = [{"identifier": "khac", "status": "idle"}]

    def cli(*args, **kw):
        calls.append(args)
        if args == ("ps",):
            return list(active)
        if args == ("server", "status"):
            return {"running": True, "port": 1234}

    monkeypatch.setattr(lmstudio, "cli", cli)
    d = Desktop("lmstudio", False, False)
    d.owned["server"] = 1234
    d.cleanup()
    assert ("server", "stop") not in calls
    active.clear()
    d.owned["server"] = 1234
    d.cleanup()
    assert calls.count(("server", "stop")) == 1


def test_tat_giua_luc_hien_thi_dia_chi():
    import io

    d = Desktop("lmstudio", False, True)
    d.listen(io.StringIO("\ufeffstop\n"))
    assert d.stop.is_set() and d.link_stop.is_set()


def test_dang_nhap_chi_sau_khi_nhan_nut(monkeypatch):
    from tools import online

    inbox = []
    calls = []

    def mock_host(**kwargs):
        if not calls:
            raise online.LoginNeeded("Cần đăng nhập.")
        kwargs["notice"](online.address("thu-noi-bo.asse"))

    monkeypatch.setattr(online, "host", mock_host)
    monkeypatch.setattr(online, "sign_in", lambda flag: calls.append("auth"))
    d = Desktop("lmstudio", False, False, lambda name, **kw: inbox.append((name, kw)))
    d.command("login")
    assert not calls and not inbox
    d.active = True
    d.command("connect")
    d.link.join(2)
    assert not calls and inbox[-1][1]["login"] == "yes"
    d.command("login")
    d.link.join(2)
    assert calls == ["auth"] and any(x[0] == "online" for x in inbox)
    d.cleanup()


def test_huy_ket_noi_khong_tao_dinh_danh(monkeypatch):
    import threading

    from tools import online

    flag = threading.Event()
    flag.set()
    monkeypatch.setattr(online, "prepare", lambda: pytest.fail("Đã hủy"))
    monkeypatch.setattr(online, "verify_web", lambda: pytest.fail("Đã hủy"))
    online.host(cancelled=flag)


@pytest.mark.skipif(os.name != "nt", reason="Kiểm tra pipe của cửa sổ Windows")
def test_phat_qr_truoc_khi_nhan_lenh_ke_tiep():
    """Không được đợi thêm một lệnh stdin mới hiện liên kết ở lần đầu bật."""
    import json
    import queue
    import threading

    script = """
import sys
from tools import desktop,online
def simulate(self):
    self.active=True
    self.linked(online.address('thu-noi-bo.asse'))
    self.stop.wait(15)
desktop.Desktop.launch=simulate
sys.argv=['tools.desktop','lmstudio','--online']
desktop.main()
"""
    with subprocess.Popen(
        [sys.executable, "-X", "utf8", "-u", "-c", script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as proc:
        reply = queue.Queue()
        threading.Thread(
            target=lambda: reply.put(proc.stdout.readline()), daemon=True
        ).start()
        try:
            line = reply.get(timeout=8)
            data = json.loads(line)
            assert data["kind"] == "online" and len(data["qr"]) > 100
        finally:
            proc.stdin.write(b"stop\r\n")
            proc.stdin.flush()
            proc.wait(timeout=9)
            assert proc.returncode == 0, proc.stderr.read().decode(
                "utf8", errors="replace"
            )[-500:]


def test_ma_tren_bang_dieu_khien_de_quet_ca_khi_hoi_mo():
    """Cỡ ảnh thật của WPF và bản phóng to đều phải đọc được cả phần mã mời."""
    import base64
    import hashlib

    import cv2
    import numpy as np

    detector = cv2.QRCodeDetector()
    for n in (19, 24, 29, 34, 39, 44, 50, 54, 59):
        tag = ("nhaminh-web-guest-" * 4)[:n].rstrip("-")
        key = base64.urlsafe_b64encode(hashlib.sha256(tag.encode()).digest()).decode()[
            :32
        ]
        addr = "https://" + tag + ".trycloudflare.com/#" + key
        img = cv2.imdecode(
            np.frombuffer(base64.b64decode(code_image(addr)), dtype=np.uint8),
            cv2.IMREAD_GRAYSCALE,
        )
        assert img.shape[0] == img.shape[1]
        # WPF dùng một nửa chiều rộng PNG, mỗi ô chiếm nguyên số điểm ảnh.
        regular = img[::2, ::2].copy()
        assert 180 <= regular.shape[0] <= 246
        assert detector.detectAndDecode(regular)[0] == addr
        assert (
            detector.detectAndDecode(cv2.GaussianBlur(regular, (5, 5), 1.1))[0] == addr
        )
        assert detector.detectAndDecode(img)[0] == addr


@pytest.mark.skipif(os.name != "nt", reason="Cần WPF và .NET Framework 4.8")
def test_quet_anh_tu_cua_so_that_truoc_va_sau_khi_thu_nho(tmp_path):
    """Đọc từ ảnh chụp bố cục WPF, không chỉ từ tệp PNG mà máy chủ đã sinh."""
    import base64
    import shutil

    import cv2
    import numpy as np

    from src.base import ROOT

    exe = shutil.copyfile(ROOT / "NhaMinh.exe", tmp_path / "NhaMinh.exe")
    qa = tmp_path / "work" / "verify-win"
    qa.mkdir(parents=True)
    address = "https://" + "thu-hien-thi-53690" + ".sea.devtunnels.ms/#" + "Q7-a" * 8
    (qa / "fixture.png").write_bytes(base64.b64decode(code_image(address)))
    subprocess.run(
        [exe, "--verify", "--layout"],
        cwd=tmp_path,
        timeout=60,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=True,
    )
    detector = cv2.QRCodeDetector()
    for name in ("guest", "narrow", "offline"):
        png = (qa / f"{name}.png").read_bytes()
        window = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
        assert detector.detectAndDecode(window)[0] == (
            "" if name == "offline" else address
        ), name


def test_khoi_dong_lai_khong_nap_them_ban_qwen_4b_dang_co(monkeypatch):
    """Phiên chạy lại có thể gặp một bản Qwen nạp với tên ngẫu nhiên."""
    from tools import lmstudio

    def fake(*cmd, **opts):
        if cmd == ("server", "status"):
            return {"running": True, "port": 1234}
        if cmd == ("ps",):
            return [
                {
                    "vision": True,
                    "identifier": "nha-minh-1111111111",
                    "modelKey": "qwen3-vl-4b-instruct",
                    "deviceIdentifier": "máy khác",
                },
                {
                    "vision": True,
                    "identifier": "nha-minh-2222222222",
                    "modelKey": "qwen3-vl-8b-instruct",
                },
                {
                    "vision": True,
                    "identifier": "nha-minh-3333333333",
                    "modelKey": "qwen3-vl-4b-instruct",
                    "status": "idle",
                },
            ]
        pytest.fail("Không cần nạp thêm hoặc dỡ mô hình đang có " + cmd[0])

    monkeypatch.setattr(lmstudio, "cli", fake)
    monkeypatch.delenv("RAG_MODEL", raising=False)
    d = Desktop("lmstudio", False, False, lambda *a, **k: None)
    try:
        d.load_provider()
        assert os.environ["RAG_MODEL"] == "nha-minh-3333333333"
    finally:
        d.cleanup()


def test_chi_co_thinking_thi_chuan_bi_instruct(monkeypatch):
    from tools import lmstudio

    keys = ["qwen3-vl-4b-thinking"]
    loads = []
    target = "qwen3-vl-4b-instruct"

    def fake(*cmd, **opts):
        if cmd == ("server", "status"):
            return {"running": True, "port": 1234}
        if cmd == ("ps",):
            return []
        if cmd == ("ls",):
            return [{"vision": True, "modelKey": key} for key in keys]
        if cmd[0] == "load":
            loads.append(cmd[1])
            return
        pytest.fail("Không cần gọi thêm dịch vụ")

    monkeypatch.setattr(lmstudio, "cli", fake)
    monkeypatch.setattr(
        lmstudio, "import_verified", lambda progress: keys.append(target)
    )
    monkeypatch.setenv("RAG_MODEL", "")
    assert lmstudio.ensure(install=True) == target
    assert loads == [target]
    assert keys == ["qwen3-vl-4b-thinking", target]
