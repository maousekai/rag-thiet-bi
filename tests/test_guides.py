"""Câu hỏi sử dụng và hỏi tiếp như trên điện thoại."""

import pytest

from src.answer import Assistant
from src.catalog import NEW
from src.chat import Chat


@pytest.fixture
def say():
    bot = Chat(Assistant())
    previous = ""

    def ask(text, **kwargs):
        nonlocal previous
        r = bot.turn({"text": text, "previous": previous, **kwargs})
        previous = r["turn"]
        return r

    return ask


def test_giu_dong_va_noi_cau_thieu(say):
    assert say("làm thế nào để vệ sinh lồng giặt?")["status"] == "ask_brand"
    a = say("LG ạ")
    assert (
        a["status"] == "guide"
        and "lấy hết đồ" in a["text"].lower()
        and a["refs"][0]["page"] == 29
    )
    assert "T2511VBTB" in a["text"] and a["suggestions"]
    b = say("Bao lâu làm một lần nhỉ?")
    assert "mỗi tháng" in b["text"] and b["refs"][0]["page"] == 28
    c = say("Bạn lấy ở trang nào?")
    assert "28" in c["text"]
    d = say("máy FV1410S4P thì sao?")
    assert not d["refs"] or "T2511" not in str(d["refs"])


def test_khong_lay_huong_dan_nut_cua_may_cua_tren_cho_cua_truoc(say):
    r = say("máy LG cửa trước muốn chỉ vắt thì bấm sao")
    assert r["status"] in {"guide", "ask_model"} and "T251" not in r["text"]
    a = say("cho mình cách vắt riêng trên FV1410S4P")
    assert (
        a["status"] == "guide"
        and a["model"] == "FV1410S4P"
        and a["refs"][0]["page"] == 29
    )
    b = say("thế chạy vệ sinh lồng giặt?")
    assert "Làm sạch lồng" in b["text"] and b["refs"][0]["page"] == 37
    c = say("còn máy WW90T3040WW/SV vắt riêng thì sao?")
    assert c["refs"][0]["page"] == 94 and "Thoát/Vắt" in c["text"]


def test_doi_chieu_hen_gio_va_huy(say):
    a = say("cách cài hẹn giờ tắt cho FTKB25ZVMV ạ")
    assert a["status"] == "guide" and "OFF" in a["text"] and a["refs"][0]["page"] == 54
    b = say("còn hủy thì sao?")
    assert "CANCEL" in b["text"] and b["refs"][0]["page"] == 54
    c = say("thế hẹn bật?")
    assert "ON" in c["text"] and "OFF" not in c["text"]


def test_nho_khoa_tre_em_khong_doi_tu_y(say):
    a = say("máy giặt LG T2512VBTB đang báo CL")
    assert a["can_follow"]
    b = say("Cái này có nguy hiểm không?")
    assert b["can_follow"] and b["refs"] == a["refs"]
    c = say("làm sao để tắt nó?")
    assert "Chương trình" in c["text"] and "3 giây" in c["text"]
    assert "Chương trình" in say("Bấm phím nào cơ?")["text"]
    d = say("còn máy LG FV1410S4P làm sao mở khóa trẻ em?")
    assert "Thêm đồ giặt" in d["text"] and "Chương trình" not in d["text"]
    assert d["refs"][0]["page"] == 31


def test_bo_sung_va_thu_lai(say):
    assert "vòi" in say("Samsung 4C")["text"]
    assert "2. " in say("Vòi vẫn mở bạn nhé")["text"]
    assert "3. " in say("Ống cũng không bị xoắn")["text"]
    assert say("máy chạy được rồi cảm ơn bạn")["status"] == "solved"


def test_co_the_hoi_hien_tuong_voi_dong_moi(say):
    a = say("EWF1142R9SC nước vẫn nằm trong lồng")
    assert "ống xả" in a["text"] and a["refs"][0]["page"] == 57
    assert "EWF1142R9SC" in str(a["refs"])
    b = say("không cấp đủ nước")
    assert b["refs"] and "ống xả" not in b["text"]


def test_model_trong_pham_vi_khong_muon_suy_rong(say):
    a = say("Tôi muốn vệ sinh lồng giặt máy Samsung WA9999ZZ")
    assert a["status"] == "not_found" and not a["refs"]
    b = say("Hướng dẫn vệ sinh lồng máy giặt LG đang bốc khói")
    assert b["danger"] and "Bật" not in b["text"] and not b.get("suggestions")


@pytest.mark.parametrize("key", list(NEW))
def test_hoi_dung_ten_muc_bang_model_khong_nhay_sang_sach_khac(key):
    book = NEW[key]
    chat = Chat(Assistant())
    for g in book["guides"]:
        r = chat.turn({"model": book["models"][0], "text": g["topic"]})
        assert r["status"] == "guide", (key, g["topic"], r["text"])
        assert r["refs"][0]["url"] == book["url"] + "#page=" + str(g["page"]), (
            key,
            g["topic"],
            r["refs"],
        )
        assert g["answer"] in r["text"]
