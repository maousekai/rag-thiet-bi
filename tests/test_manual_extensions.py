"""Tình huống khác nhau giữa các dòng máy có cùng hãng và mã."""

from src.answer import Assistant
from src.catalog import BOOKS, MODELS, NEW
from src.chat import Chat


def test_dung_sach_cung_ma_khac_muc_xu_ly():
    chat = Chat(Assistant())
    a = chat.turn({"text": "Máy giặt LG bị dE"})
    assert (
        a["status"] == "ask_model"
        and not a["can_follow"]
        and "model" in a["text"].lower()
    )
    b = chat.turn({"text": "loại cửa ngang ạ", "previous": a["turn"]})
    assert b["status"] == "ask_model" and not b["can_follow"]
    c = chat.turn({"text": "FV1410S4P", "previous": b["turn"]})
    assert c["danger"] and not c["can_follow"] and "cảm biến cửa" in c["text"]
    assert c["refs"][0]["page"] == 41 and "Ngắt điện" in c["text"]
    d = chat.turn({"text": "máy T2512VBTB", "previous": a["turn"]})
    assert d["can_follow"] and d["refs"][0]["page"] == 31 and "Đóng cửa" in d["text"]
    e = chat.turn({"text": "FV1409S4W báo dE"})
    assert e["can_follow"] and e["refs"][0]["page"] == 43


def test_samsung_model_moi_va_hau_to():
    chat = Chat(Assistant())
    danger = chat.turn({"text": "máy nhà mình WA12T5360BY/SV hiện mã 9C4"})
    assert danger["danger"] and not danger["can_follow"] and danger["refs"]
    r = chat.turn({"text": "máy WW90T3040WWSV báo 4C"})
    assert r["model"] == "WW90T3040WW" and r["can_follow"]
    assert r["refs"][0]["url"].startswith(BOOKS[MODELS["WW90T3040WW"]]["url"])
    assert chat.turn({"previous": r["turn"], "text": "mình thử rồi mà không được"})[
        "status"
    ] in {"answer", "handoff"}
    assert not chat.turn({"text": "Máy LG WW90T3040WW lỗi DE"})["refs"]


def test_tranh_nham_giua_hai_kieu_lap_ong():
    r = Chat(Assistant()).turn({"text": "Samsung LC", "effort": "quick"})
    assert r["status"] == "ask_model" and "sàn" not in r["text"] and not r["can_follow"]


def test_toan_bo_ma_da_bien_soan():
    chat = Chat(Assistant())
    options = {
        b["brand"]: [m for m, v in MODELS.items() if BOOKS[v]["brand"] == b["brand"]]
        for b in NEW.values()
    }
    for b in NEW.values():
        for model in b["models"]:
            assert model in options[b["brand"]]
        for row in b["codes"]:
            text = b["models"][0] + " báo " + row["code"]
            result = chat.turn({"text": text})
            assert result["status"] == "answer" and result["refs"], text
            assert result["refs"][0]["url"] == b["url"] + "#page=" + str(row["page"]), (
                text
            )
            if row["danger"]:
                assert (
                    result["danger"]
                    and not result["can_follow"]
                    and "Ngắt điện" in result["text"]
                ), text
