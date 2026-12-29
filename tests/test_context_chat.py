"""Tình huống hỏi đáp nhiều lượt qua đúng giao diện web gửi lên máy chủ."""

import pytest

from src.answer import Assistant
from src.chat import Chat


@pytest.fixture()
def say():
    bot = Chat(Assistant())
    prev = ""

    def step(text="", **kw):
        nonlocal prev
        result = bot.turn({"previous": prev, "text": text, **kw})
        prev = result["turn"]
        return result

    return step


@pytest.mark.parametrize(
    "phrase",
    [
        "máy Samsung bạn ơi",
        "của hãng samsung ạ",
        "nhà em dùng Sam Sung",
        "SS đó ạ",
        "Samsung cửa trên",
    ],
)
def test_bo_sung_hang_bang_loi(say, phrase):
    first = say("máy giặt ở nhà báo 4C")
    assert first["status"] == "ask_brand"
    r = say(phrase)
    assert r["status"] == "answer" and "4C" in r["text"] and r["refs"][0]["page"] == 47
    assert "vòi" in r["text"] and "2. " not in r["text"]


def test_giai_thich_va_tra_nguon_khong_lam_mat_buoc(say):
    a = say("Máy Samsung bị 4C")
    assert a["can_follow"] and "vòi" in a["text"]
    b = say("Sao lại bị vậy bạn?")
    assert "nước" in b["text"] and b["refs"] == a["refs"] and "2. " not in b["text"]
    c = say("Cái này ở trang nào thế?")
    assert "47" in c["text"] and c["can_follow"]
    d = say("Mình mở vòi rồi mà vẫn bị bạn ơi")
    assert "2. " in d["text"] and "ống cấp" in d["text"]
    e = say("Nhắc lại bước đầu cho mình")
    assert "1. " in e["text"] and "vòi" in e["text"]
    f = say("Bước tiếp là gì?")
    assert "3. " in f["text"]
    g = say("Đã hết rồi, cảm ơn nha")
    assert g["status"] == "solved" and not g["can_follow"]


def test_nhan_hang_truoc_ma_va_doi_thiet_bi(say):
    start = say("Mình dùng máy giặt LG")
    assert start["status"] == "ask_detail" and "LG" in start["text"]
    code = say("Nó báo IE á")
    assert "IE" in code["text"] and code["refs"][0]["page"] == 31
    r = say("mình nhầm, còn OE thì sao?")
    assert "OE" in r["text"] and "xả" in r["text"]
    s = say("thế 5C nghĩa là sao?")
    assert s["status"] == "ask_brand"
    assert "5C" in say("máy Samsung ạ")["text"]
    t = say("Máy khác lại báo 4C")
    assert t["status"] == "ask_brand"


def test_hoi_lai_sau_cam_on_va_chua_het(say):
    first = say("máy LG T2512VBTB báo dE")
    assert first["can_follow"]
    assert "LG" in say("cảm ơn bạn")["text"]
    assert say("Đóng nắp rồi mà vẫn bị bạn ạ")["status"] == "handoff"


def test_hieu_cau_mo_ta_doi_thuong(say):
    assert (
        say("Nước vẫn nằm trong lồng giặt, làm sao bây giờ?")["status"] == "ask_brand"
    )
    answer = say("của hãng samsung ạ")
    assert "5C" in answer["text"] and "xả" in answer["text"]
    assert "máy" in say("sao bạn lại đoán vậy?")["text"].lower()


def test_tro_giup_dung_luc(say):
    assert say("bạn có thể giúp gì được cho mình?")["status"] == "help"
    assert say("hôm nay thời tiết sao nhỉ")["status"] == "help"
    assert say("Cho mình xem các hãng hỗ trợ")["status"] == "help"
    assert "Samsung" in say("Hỗ trợ những máy nào vậy em")["text"]
