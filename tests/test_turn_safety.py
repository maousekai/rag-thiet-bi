"""Hồi quy cho tương tác nhiều lượt, không dùng ảnh trong tập test."""

import pytest
from PIL import Image

from src.answer import Assistant
from src.chat import Chat
from src.interaction import Interaction
from src.view import header


class Eye:
    def __init__(self, **seen):
        self.seen = seen

    def see(self, _image):
        return self.seen

    def choose(self, *args):
        return None


@pytest.mark.parametrize(
    "symptom",
    [
        "sờ vỏ máy bị giật",
        "tôi sờ vỏ thấy tê",
        "so vo may bi giat",
        "có điện trên vỏ máy",
        "vỏ máy bị nhiễm điện",
        "bị giật nhẹ khi mở cửa",
        "giật tê tay",
    ],
)
def test_cham_may_nguy_hiem(symptom):
    turn = Chat(Assistant()).turn({"text": "LG CL, " + symptom})
    assert turn["status"] == "emergency" and not turn["refs"]
    assert "Bật nguồn" not in turn["text"]


@pytest.mark.parametrize(
    "s", ["rò khí", "bị rò ga", "ro ri khi ga", "xì ga", "có mùi khí gas", "có mùi ga"]
)
def test_khi_chay_khong_dung_cong_tac(s):
    turn = Chat(Assistant()).turn({"text": "Samsung 4C " + s})
    assert turn["status"] == "emergency" and "không bật/tắt" in turn["text"]


def test_khong_tu_khoi_dong_lai_sau_khan_cap():
    chat = Chat(Assistant())
    a = chat.turn({"text": "LG đang bốc khói"})
    b = chat.turn({"text": "LG CL", "previous": a["turn"]})
    assert b["danger"] and "Bật nguồn" not in b["text"] and not b["can_follow"]
    c = chat.turn({"text": "Samsung 4C"})
    assert c["can_follow"]
    d = chat.turn({"action": "no", "previous": c["turn"], "text": "LG LE"})
    assert d["danger"] and "ống cấp" not in d["text"]
    e = chat.turn({"action": "no", "previous": c["turn"], "brand": "LG"})
    assert not e["can_follow"] and "ống cấp" not in e["text"]


@pytest.mark.parametrize("action", ["blink", "sample", "photo"])
def test_caption_truoc_nut(action):
    chat = Chat(Assistant(llm=Eye(brand="LG", code="IE")))
    r = chat.turn({"action": action, "text": "LG LE", "image": "không hợp lệ"})
    assert r["danger"] and "Ngắt điện" in r["text"] and not r["reading"]


def test_anh_khong_bo_model_da_ghim():
    chat = Chat(Assistant(llm=Eye(brand="Electrolux", code="E10")))
    a = chat.turn({"action": "sample", "brand": "Electrolux", "model": "EWF1141R9SB"})
    assert a["reading"]["model"] == "EWF1141R9SB"
    b = chat.turn(
        {
            "action": "confirm",
            "previous": a["turn"],
            "brand": "Electrolux",
            "model": "",
            "codes": "E10",
        }
    )
    assert b["status"] == "not_found" and not b["refs"]


def test_may_co_model_khac_phai_xac_minh():
    chat = Chat(Assistant(llm=Eye(brand="LG", model="T2512VBTB", code="IE")))
    a = chat.turn({"action": "sample", "brand": "LG", "model": "T2511VBTB"})
    assert a["reading"]["status"] == "conflict"
    assert not a["refs"]


def test_nhieu_ma_khong_bo_ma_nguy_hiem():
    ui = Interaction(
        Assistant(llm=Eye(brand="LG", code=["IE", "LE", "?E"], quality="uncertain"))
    )
    x, r = ui.read(Image.new("RGB", (10, 10)), "", "")
    assert not r.steps and not r.sources
    assert {"IE", "LE"}.issubset(set(x.codes))
    assert not ui.commit(x, "LG", "", "IE", "").steps
    accepted = ui.commit(x, "LG", "", "IE, LE", "")
    assert accepted.danger and "Mở hết" not in accepted.text


def test_khong_dan_den_remote_sai_loai_may():
    chat = Chat(Assistant())
    for d in [
        {"text": "Máy giặt Panasonic đèn nháy"},
        {"action": "blink", "brand": "Panasonic", "model": "T2512VBTB"},
        {"action": "blink", "text": "máy giặt", "brand": "Daikin"},
    ]:
        r = chat.turn(d)
        assert r["status"] == "not_found" and not r["refs"] and "CHECK" not in r["text"]


def test_che_do_co_dien():
    assert "LM Studio" in header("lite", "lmstudio")
    assert "Ollama" in header("lite", "ollama")


def test_nhay_tu_anh_phai_xac_nhan():
    chat = Chat(Assistant(llm=Eye(brand="Panasonic", quality="blink")))
    first = chat.turn({"action": "sample"})
    assert (
        first["reading"]["status"] == "blink"
        and not first["refs"]
        and "CHECK" not in first["text"]
    )
    second = chat.turn(
        {"action": "blink", "previous": first["turn"], "brand": "Panasonic"}
    )
    assert "CHECK" in second["text"] and second["refs"][0]["page"] == 18


def test_nhieu_ma_an_toan_co_tom_tat():
    chat = Chat(Assistant())
    a = chat.turn({"text": "Máy giặt Samsung báo 4C và 5C"})
    assert a["can_follow"]
    b = chat.turn({"action": "no", "previous": a["turn"]})
    assert b["status"] == "handoff" and all(
        z in b["text"] for z in ("4C", "5C", "ống xả", "vòi cấp")
    )


def test_chu_thich_anh_co_ma_nguy_hiem_khong_biet_hang():
    chat = Chat(Assistant(llm=Eye(brand="LG", code="IE")))
    a = chat.turn({"action": "sample", "text": "còn thấy LE"})
    assert a["reading"] and set(a["reading"]["codes"]) == {"IE", "LE"} and not a["refs"]
    b = chat.turn(
        {"action": "confirm", "previous": a["turn"], "brand": "LG", "codes": "IE"}
    )
    assert not b["can_follow"] and "Mở hết" not in b["text"]


@pytest.mark.parametrize(
    "words",
    [
        "Sờ vào máy LG DE tê tê",
        "Rờ vào vỏ bị tê người khi máy LG báo CL",
        "Đụng máy lạnh là thấy tê ở đầu ngón tay",
        "LG CL bị tê lúc chạm máy",
        "LG CL so vao thay te te",
        "LG CL, tay chạm máy bị giật và máy rò nước",
        "Samsung 4C máy bị rò điện, mùi khí gas",
    ],
)
def test_cham_dien_bang_cach_noi_thuong_ngay(words):
    r = Chat(Assistant()).turn({"text": words})
    assert r["status"] == "emergency" and not r["can_follow"] and not r["refs"]


def test_den_nhay_can_hoi_hang_va_dung_remote():
    chat = Chat(Assistant())
    for start in [
        {"action": "blink"},
        {"text": "Máy chỉ nháy đèn"},
        {"text": "Đèn TIMER nhấp nháy"},
    ]:
        q = chat.turn(start)
        assert q["status"] == "ask_brand"
        r = chat.turn({"previous": q["turn"], "text": "Panasonic"})
        assert (
            r["status"] == "blink"
            and "CHECK" in r["text"]
            and r["refs"][0]["page"] == 18
        )
    r = chat.turn({"text": "Máy Daikin chớp đèn liên tục"})
    assert r["status"] == "blink" and "CANCEL" in r["text"]


def test_thu_hien_thi_dau_gach_ma_dien_thoai():
    chat = Chat(Assistant())
    for code in ("H-19", "H–19", "h-19"):
        r = chat.turn({"text": "Máy điều hoà Panasonic báo " + code})
        assert r["danger"] and r["refs"][0]["page"] == 18
        assert not r["can_follow"]
    assert chat.turn({"text": "Máy giặt Panasonic H-19"})["status"] == "not_found"
    assert chat.turn({"text": "LG CL sau khởi động"})["status"] == "answer"


def test_khong_loi_dung_luot_qua_han_de_tiep_tuc():
    chat = Chat(Assistant())
    r = chat.turn({"text": "LG CL", "previous": "khong-con", "afterDanger": True})
    assert r["danger"] and r["status"] == "stop" and not r["can_follow"]
