import base64

import pytest

from src.answer import Assistant
from src.base import ROOT
from src.chat import Chat


@pytest.fixture
def chat():
    return Chat(Assistant())


def test_hoi_tiep_hang_va_phan_hoi(chat):
    a = chat.turn({"text": "Máy giặt báo 4C"})
    assert a["status"] == "ask_brand"
    b = chat.turn({"text": "Samsung", "previous": a["turn"]})
    assert b["status"] == "answer" and b["can_follow"]
    assert b["refs"][0]["url"].endswith("#page=47")
    assert "1. " in b["text"] and "2. " not in b["text"]
    c = chat.turn({"text": "Chưa hết", "previous": b["turn"]})
    assert "2. " in c["text"] and "1. " not in c["text"]
    d = chat.turn({"action": "yes", "previous": c["turn"]})
    assert d["status"] == "solved" and not d["can_follow"]


def test_chon_hang_moi_khi_doi_may(chat):
    a = chat.turn({"text": "4C"})
    b = chat.turn({"text": "LG CL", "previous": a["turn"]})
    assert "CL" in b["text"] and "4C" not in b["text"]
    c = chat.turn({"text": "5C", "previous": b["turn"]})
    assert c["status"] == "ask_brand"


def test_nguy_hiem_uu_tien_truoc_anh_va_nut(chat):
    a = chat.turn({"text": "Samsung 4C"})
    for action in ["no", "yes", "confirm", "photo", "pages", "lookup", "blink"]:
        p = chat.turn(
            {
                "action": action,
                "previous": a["turn"],
                "text": "máy bốc khói",
                "image": "không hợp lệ",
            }
        )
        assert p["status"] == "emergency" and p["danger"] and "114" in p["text"]
        assert not p["can_follow"] and not p.get("reading")
    d = chat.turn({"text": "LG LE"})
    assert d["danger"] and not d["can_follow"] and "Ngắt điện" in d["text"]
    assert "30 phút" not in d["text"]
    assert chat.turn({"action": "no", "previous": d["turn"]})["status"] != "answer"


def test_xac_nhan_anh_gan_voi_luot_khong_luu_anh():
    class Eye:
        def see(self, image):
            return {"brand": "LG", "code": "DE", "model": "T2512VBTB"}

    chat = Chat(Assistant(llm=Eye()))
    data = base64.b64encode((ROOT / "examples/panel.png").read_bytes()).decode()
    a = chat.turn({"action": "photo", "image": data})
    assert a["reading"]["codes"] == ["DE"] and not a["refs"]
    assert not a["can_follow"] and "trang 31" not in a["text"]
    assert data not in str(vars(chat))
    confirm = {"action": "confirm", "model": "T2512VBTB", "codes": "DE", "brand": "LG"}
    assert chat.turn(confirm)["status"] != "answer"
    assert chat.turn({**confirm, "previous": "khong-co-luot"})["status"] != "answer"
    chat.ui.assistant.llm = None
    b = chat.turn({**confirm, "previous": a["turn"]})
    assert b["refs"][0]["page"] == 31 and b["can_follow"]
    chat.forget(a["turn"])
    assert chat.turn({**confirm, "previous": a["turn"]})["status"] != "answer"


def test_gioi_han_phien_va_dau_vao(chat):
    for payload in [
        {"text": "a" * 1201},
        {"text": []},
        {"brand": "Khác"},
        {"action": "xoa"},
        {"image": "D:/data/image.jpeg", "action": "photo"},
        None,
    ]:
        with pytest.raises((TypeError, ValueError)):
            chat.turn(payload)
    assert chat.turn({"text": "Xin chào"})["status"] == "help"
    assert chat.turn({"action": "blink", "brand": "Panasonic"})["refs"][0]["page"] == 18


def test_khong_dung_luot_cu_qua_han():
    now = [5]
    chat = Chat(Assistant(), clock=lambda: now[0], ttl=10, limit=2)
    a = chat.turn({"text": "Samsung 4C"})
    b = chat.turn({"text": "Samsung 5C"})
    c = chat.turn({"text": "LG CL"})
    assert chat.turn({"action": "no", "previous": a["turn"]})["status"] == "expired"
    now[0] += 11
    for old in [b, c]:
        assert (
            chat.turn({"action": "no", "previous": old["turn"]})["status"] == "expired"
        )


def test_anh_trong_suot_duoc_dat_len_nen_trang_nhu_trinh_duyet():
    from io import BytesIO

    from PIL import Image

    from src.chat import decode_image

    for kind in ("RGBA", "LA", "P"):
        im = Image.new(kind, (100, 50))
        if kind == "P":
            im.info["transparency"] = 0
        if kind == "RGBA":
            im.putpixel((1, 1), (255, 0, 0, 128))
            im.putpixel((2, 1), (0, 0, 30, 255))
        b = BytesIO()
        im.save(b, format="PNG")
        got = decode_image(base64.b64encode(b.getvalue()).decode("ascii"))
        assert got.mode == "RGB" and got.getpixel((0, 0)) == (255, 255, 255)
        if kind == "RGBA":
            assert got.getpixel((1, 1)) == (255, 127, 127)
            assert got.getpixel((2, 1)) == (0, 0, 30)
