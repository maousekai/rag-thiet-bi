"""Tùy chọn xử lý chỉ có hiệu lực trên lượt đang gửi."""

import pytest

from src.answer import Assistant
from src.chat import Chat


class Eye:
    def __init__(self):
        self.calls = []

    def choose(self, text, hits):
        self.calls.append("text")
        return hits[0]

    def see(self, image):
        self.calls.append("photo")
        return {"brand": "LG", "code": "DE"}


def test_chon_muc_theo_luot(monkeypatch):
    eye = Eye()
    monkeypatch.setattr(
        "src.panel.local_ocr", lambda img: {"brand": "LG", "code": "IE"}
    )
    chat = Chat(Assistant(llm=eye))
    plain = chat.turn({"text": "Samsung 4C", "effort": "quick"})
    scan = chat.turn({"action": "sample", "effort": "quick"})
    assert plain["can_follow"] and scan["reading"]["codes"] == ["IE"]
    assert eye.calls == []
    r = chat.turn({"text": "Samsung 4C"})
    assert r["method"] == "llm_verified" and eye.calls == ["text"]
    with pytest.raises(ValueError):
        chat.turn({"text": "LG CL", "effort": "custom"})


def test_kiem_tra_cheo(monkeypatch):
    eye = Eye()
    chat = Chat(Assistant(llm=eye))
    r = chat.turn({"text": "Samsung 4C", "effort": "careful"})
    assert r["method"] == "cross_checked" and r["can_follow"]
    monkeypatch.setattr(
        "src.panel.local_ocr", lambda img: {"brand": "LG", "code": "LE"}
    )
    scanned = chat.turn({"action": "sample", "effort": "careful"})
    assert scanned["reading"]["status"] == "conflict" and not scanned["refs"]
    assert "DE" in scanned["text"] and "LE" in scanned["text"]
    refused = chat.turn(
        {"action": "confirm", "previous": scanned["turn"], "codes": "DE", "brand": "LG"}
    )
    assert not refused["can_follow"]
    monkeypatch.setattr(
        "src.panel.local_ocr", lambda img: {"brand": "LG", "code": "DE"}
    )
    same = chat.turn({"action": "sample", "effort": "careful"})
    assert same["method"] == "photo_checked" and same["reading"]["codes"] == ["DE"]
    assert not same["can_follow"] and not same["refs"]


@pytest.mark.parametrize("level", ["quick", "balanced", "careful"])
def test_khan_cap_truoc_moi_muc(level):
    eye = Eye()
    chat = Chat(Assistant(llm=eye))
    start = chat.turn({"action": "photo", "text": "máy có mùi gas", "effort": level})
    assert start["danger"] and not eye.calls
    second = chat.turn({"text": "bị giật", "previous": start["turn"], "effort": level})
    assert "không bật/tắt" in second["text"] and not eye.calls
    third = chat.turn({"text": "LG CL", "previous": second["turn"], "effort": level})
    assert not third["can_follow"] and not eye.calls


def test_anh_ma_nguy_hiem_khong_duoc_bo_khi_chup_mo(monkeypatch):
    eye = Eye()
    chat = Chat(Assistant(llm=eye))
    monkeypatch.setattr(
        "src.panel.local_ocr",
        lambda img: {"brand": "LG", "code": "DE", "model": "T2512VBTB"},
    )
    scan = chat.turn({"action": "sample", "effort": "careful"})
    assert scan["reading"]["model"] == "T2512VBTB"
    assert not scan["can_follow"]
    monkeypatch.setattr(
        "src.panel.local_ocr", lambda img: {"brand": "Samsung", "code": "4C"}
    )
    a = chat.turn({"action": "sample", "effort": "careful"})
    assert a["reading"]["status"] == "conflict" and not a["can_follow"]
