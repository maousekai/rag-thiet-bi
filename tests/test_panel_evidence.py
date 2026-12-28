"""Đối chiếu dữ kiện từ ảnh trước khi điền biểu mẫu xác nhận của bản chat."""

import pytest

from src.answer import Assistant
from src.chat import Chat


class Camera:
    def __init__(self, **fields):
        self.fields = fields

    def see(self, _image):
        return self.fields

    def choose(self, _text, hits):
        return hits[0]


def test_e40_khong_suy_ra_hang_tu_ma_hoac_giu_model_tu_doan():
    chat = Chat(Assistant(llm=Camera(brand="Samsung", model="EWF9000", code="E40")))
    result = chat.turn({"action": "sample"})
    scan = result["reading"]
    assert scan["status"] == "ask_brand" and scan["codes"] == ["E40"]
    assert not scan["brand"] and not scan["model"]
    assert not result["refs"] and not result["can_follow"]
    packet = {"action": "confirm", "codes": "E40", "previous": result["turn"]}
    assert chat.turn(packet)["status"] == "ask_brand"
    assert chat.turn({**packet, "brand": "Electrolux"})["status"] == "answer"


@pytest.mark.parametrize(
    ("brand", "model", "code", "status"),
    [
        ("Electrolux", "EWF1024M3SSB", None, "retake"),
        ("Daikin", "ARC46A2Y", None, "retake"),
        ("LG", "T2999VBXX", "DE", "confirm"),
        ("LG", "T2512VBTB", "DE", "confirm"),
    ],
)
def test_chi_dien_model_co_trong_danh_muc(brand, model, code, status):
    chat = Chat(Assistant(llm=Camera(brand=brand, model=model, code=code)))
    scan = chat.turn({"action": "sample"})["reading"]
    assert scan["status"] == status
    assert scan["model"] == (model if model == "T2512VBTB" else "")
    assert scan["brand"] == (brand if code else "")


@pytest.mark.parametrize("numbers", ["27", ["15", "000"], "18"])
def test_nhiet_do_va_gio_khong_thanh_ma_loi(numbers):
    chat = Chat(Assistant(llm=Camera(brand="Daikin", code=numbers)))
    r = chat.turn({"action": "sample"})
    assert r["reading"]["status"] == "retake"
    assert not r["reading"]["codes"] and "nhiệt độ" in r["text"]
    assert not r["can_follow"] and not r["refs"]
    confirmed = chat.turn(
        {"action": "confirm", "previous": r["turn"], "brand": "Daikin", "codes": "00"}
    )
    assert confirmed["status"] == "pending" and not confirmed["refs"]


def test_khong_loai_ma_00_daikin():
    chat = Chat(Assistant(llm=Camera(brand="Daikin", code="00")))
    r = chat.turn({"action": "sample"})
    assert r["reading"]["status"] == "confirm" and r["reading"]["codes"] == ["00"]
    assert not r["refs"] and not r["can_follow"]


def test_vach_so_can_kiem_tra_lai_khong_sua_ma_co_chu():
    chat = Chat(Assistant(llm=Camera(code=["18", "6E"])))
    r = chat.turn({"action": "sample"})
    assert r["reading"]["status"] == "retake" and "6E" in r["text"]
    assert not r["can_follow"] and not r["refs"]


@pytest.mark.parametrize("codes", [["18", "IE", "LE"], ["18", "IE, LE"]])
def test_khong_bo_ma_nguy_hiem_canh_so_chi_gio(codes):
    chat = Chat(Assistant(llm=Camera(brand="LG", code=codes)))
    r = chat.turn({"action": "sample"})
    assert r["reading"]["codes"] == ["IE", "LE"]
    assert not r["can_follow"] and not r["refs"]
    unsafe = chat.turn(
        {"action": "confirm", "previous": r["turn"], "brand": "LG", "codes": "IE"}
    )
    assert unsafe["danger"] and not unsafe["can_follow"]


@pytest.mark.parametrize(
    ("ocr", "expected"),
    [
        ({"brand": "Samsung", "code": "E40"}, "ask_brand"),
        ({"code": ["E40", "O18"]}, "conflict"),
    ],
)
def test_soat_ky_khong_khoi_phuc_hang_thieu_can_cu(monkeypatch, ocr, expected):
    monkeypatch.setattr("src.panel.local_ocr", lambda _: ocr)
    chat = Chat(Assistant(llm=Camera(brand="Samsung", model="EWF9000", code="E40")))
    r = chat.turn({"action": "sample", "effort": "careful"})
    assert r["reading"]["status"] == expected
    assert not r["reading"]["brand"] and not r["reading"]["model"]
    assert not r["refs"] and not r["can_follow"]


def test_ma_co_chu_ngoai_sach_van_de_nguoi_dung_xac_nhan():
    chat = Chat(Assistant(llm=Camera(brand="LG", code="6E")))
    r = chat.turn({"action": "sample", "brand": "LG"})
    assert r["reading"]["brand"] == "LG" and r["reading"]["codes"] == ["6E"]
    a = chat.turn(
        {"action": "confirm", "previous": r["turn"], "brand": "LG", "codes": "6E"}
    )
    assert a["status"] == "not_found" and not a["refs"] and not a["can_follow"]


def test_anh_mo_giu_goi_y_ma_nhung_khong_tu_dien_model():
    camera = Camera(brand="LG", model="T2512VBTB", code="?E", quality="uncertain")
    chat = Chat(Assistant(llm=camera))
    scan = chat.turn({"action": "sample"})["reading"]
    assert scan["status"] == "uncertain" and scan["options"]
    assert scan["brand"] == "LG" and not scan["model"]
    chosen = chat.turn({"action": "sample", "brand": "LG", "model": "T2512VBTB"})
    assert chosen["reading"]["model"] == "T2512VBTB"


@pytest.mark.parametrize(
    ("details", "chosen"),
    [
        ({"brand": "Samsung", "model": "EWF9024P5WB", "code": "E40"}, {}),
        ({"brand": "LG", "model": "T2999VBXX", "code": "DE"}, {"model": "T2512VBTB"}),
        ({"brand": "Daikin", "code": "U4"}, {"text": "Máy giặt"}),
    ],
)
def test_khong_tu_doi_thiet_bi_khi_co_mau_thuan(details, chosen):
    chat = Chat(Assistant(llm=Camera(**details)))
    r = chat.turn({"action": "sample", **chosen})
    assert r["reading"]["status"] == "conflict"
    assert not r["refs"] and not r["can_follow"]
