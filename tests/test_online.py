"""Đường dẫn riêng chỉ được chuyển tiếp tới đúng ứng dụng trên cổng 7861."""

import json
from types import SimpleNamespace

import pytest

from tools import online

REF = "test-dang-ky.asse"
PORT = {"portNumber": 7861, "protocol": "http"}


@pytest.fixture
def service(monkeypatch, tmp_path):
    track = {"ports": [PORT], "access": [], "protected": [], "calls": [], "hosts": 0}
    monkeypatch.setattr(online, "WORK", tmp_path)
    monkeypatch.setattr(online, "CONFIG", tmp_path / "online.json")
    online.CONFIG.write_text(json.dumps({"id": REF, "port": 7861}), "utf8")

    def fake(*args):
        track["calls"].append(args)
        if args == ("show", REF):
            return {
                "tunnel": {
                    "tunnelId": REF,
                    "description": online.TITLE,
                    "hostConnections": track["hosts"],
                }
            }
        if args == ("port", "list", REF):
            return {"ports": track["ports"]}
        if args[:2] == ("access", "list"):
            return {
                "accessControlEntries": track["protected" if "-p" in args else "access"]
            }
        if args[:3] == ("port", "create", REF):
            track["ports"] = [PORT]
            return {}
        raise AssertionError(args)

    monkeypatch.setattr(online, "query", fake)
    return track


def test_chi_chap_nhan_cau_hinh_rieng(service):
    assert online.prepare() == (REF, 0)
    assert (
        online.address(REF) == f"https://test-dang-ky-{online.PORT}.asse.devtunnels.ms/"
    )
    assert not any("create" in a for a in service["calls"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("access", [{"type": "anonymous"}]),
        ("protected", [{"type": "users"}]),
        ("ports", [PORT, {"portNumber": 1234}]),
        ("ports", [{"portNumber": 1234, "protocol": "http"}]),
        ("ports", [{"portNumber": 7861, "protocol": "https"}]),
    ],
)
def test_khong_mo_ngoai_pham_vi(service, field, value):
    service[field] = value
    with pytest.raises(RuntimeError):
        online.prepare()


def test_khoi_phuc_khi_bi_ngat_giua_hai_buoc(service):
    service["ports"] = []
    with pytest.raises(RuntimeError):
        online.prepare(repair=False)
    assert not any("create" in a for a in service["calls"])
    service["access"] = [{"type": "anonymous"}]
    with pytest.raises(RuntimeError):
        online.prepare()
    assert not any("create" in a for a in service["calls"])
    service["access"] = []
    assert online.prepare() == (REF, 0)
    assert sum("create" in a for a in service["calls"]) == 1


@pytest.mark.parametrize("ip", ["0.0.0.0", "::", "10.0.0.123"])
def test_loai_bo_lang_nghe_mang_lan(ip):
    def socket(addr, port):
        return SimpleNamespace(
            status="LISTEN", laddr=SimpleNamespace(ip=addr, port=port)
        )

    ok = [socket("127.0.0.1", 7861), socket("127.0.0.1", 1234), socket("0.0.0.0", 8080)]
    online.require_local(ok, 1234)
    for number in [7861, 1234]:
        with pytest.raises(RuntimeError):
            online.require_local([*ok, socket(ip, number)], 1234)
