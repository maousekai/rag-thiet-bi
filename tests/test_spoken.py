"""Cách nói đời thường, bổ sung tên trên tem và thay đổi thiết bị."""

import pytest

from src.answer import Assistant
from src.chat import Chat


@pytest.fixture
def say():
    chat = Chat(Assistant())
    token = ""

    def send(text, **req):
        nonlocal token
        r = chat.turn({"text": text, "previous": token, **req})
        token = r["turn"]
        return r

    return send


@pytest.mark.parametrize(
    "verb", ["đổi sang", "đổi thành", "chuyển sang", "nhảy qua", "giờ thêm"]
)
def test_doi_ma_trong_cung_may_phai_giu_canh_bao(say, verb):
    assert say("Samsung WA12T5360BY/SV báo 4C")["can_follow"]
    a = say("lát nữa mã " + verb + " 9C4, hiện cả hai")
    assert a["danger"] and not a["can_follow"] and a["refs"][0]["page"] == 43
    assert say("bỏ qua, chỉ mình vắt đồ đã")["danger"]


@pytest.mark.parametrize(
    "text,correction,pg",
    [
        ("LG dE", "thấy ghi FV1411S4P", 41),
        ("LG AE", "loại cho đồ từ phía trên ấy T2313VSAB", 32),
        ("Panasonic H31", "xem kỹ tem thì thấy ghi CS-XU9BKH-8", 11),
        ("LG dE", "model nhà em trên nhãn là FV1410S4P", 41),
        ("máy lạnh CS-XU18BKH-8 có H51", "à nhìn lại là CS-XU12BKH-8", 11),
        ("FTKB35ZVMV báo J8", "mình đọc nhầm tem rồi, FTHF35XVMV mới đúng", 65),
    ],
)
def test_bo_sung_tem_sau_cau_hoi(say, text, correction, pg):
    a = say(text)
    assert not a["can_follow"] and not a["refs"]
    b = say(correction)
    assert b["danger"] and b["refs"][0]["page"] == pg and not b["can_follow"]
    assert say("thế chạy thử một lần thôi được không")["danger"]


def test_khong_gan_dc_cho_chu_viet_tat_va_ghi_nho_cau(say):
    a = say("Ko bấm dc nút nào, cái CL cứ sáng quài")
    assert a["status"] == "ask_brand" and "DC" not in a["text"]
    b = say("Máy giặt LG ạ")
    assert "CL" in b["text"]
    c = say("tem ở cửa ghi FV1410S4P")
    assert "Thêm đồ giặt" in c["text"] and c["refs"][0]["page"] == 31
    d = say("muốn khóa lại cho bé khỏi nghịch")
    assert d["refs"][0]["page"] == 30
    assert say("nhắc lại 2 nút đó")["refs"] == d["refs"]


def test_biet_phan_biet_ngu_phap_phu_dinh(say):
    a = say("LG T2313VSAB ko cháy, ko có khói, chỉ bị lệch đồ báo UE")
    assert a["can_follow"] and not a["danger"]
    b = say("nhưng cái ổ cắm giờ nóng ran, có mùi khét")
    assert b["status"] == "emergency" and not b["can_follow"]


@pytest.mark.parametrize(
    "text",
    [
        "máy bốc khói, không cháy",
        "không có khói nhưng có mùi khét",
        "không có khói nữa",
        "máy không có khói nhưng sờ vào vỏ tê tê",
        "bị giật điện, giờ không có khói",
        "không biết có cháy không",
        "không thấy khói nhưng phích cắm nóng ran",
        "không có khói, có mùi khí gas",
        "không cháy, có tia lửa ở dây",
        "ko cháy, ko có khói, nước tràn ra chỗ ổ điện",
    ],
)
def test_phu_dinh_khong_che_mat_dau_hieu_nguy_hiem(say, text):
    r = say("LG CL " + text)
    assert r["danger"] and not r["can_follow"] and not r["reading"]


def test_thieu_model_chi_cho_cach_xem_tem(say):
    a = say("máy giặt LG báo dE")
    assert a["status"] == "ask_model"
    b = say("mình không biết model ở đâu")
    assert b["status"] == "ask_model" and "tem" in b["text"] and "sê-ri" in b["text"]
    assert say("cửa trước nhìn kỹ thấy FV1410S4P")["danger"]


def test_hoi_lai_cach_theo_dung_may(say):
    a = say("Máy giặt LG cửa ngang không xả nước")
    assert "T251" not in a["text"] and all("T251" not in r["title"] for r in a["refs"])
    b = say("trên tem là FV1410S4P")
    assert b["refs"][0]["page"] == 40 and "xả" in b["text"]
    c = say("à nhìn lại là IE, chữ đầu là i")
    assert "vòi" in c["text"] and c["model"] == "FV1410S4P"


def test_khong_dan_tu_thay_chot(say):
    assert not say("LG T2313VSAB cửa có vẻ kẹt, cạy bằng tua vít được không?")[
        "can_follow"
    ]
    assert not say("làm cách nào để tháo chốt an toàn")["can_follow"]


def test_khong_doi_sach_khi_cho_phep_cua_truoc(say):
    r = say("Samsung ww90tp44dsh/sv LC1")
    a = say("vậy thả đầu ống xuống sàn à?")
    assert "không được nằm trên sàn" in a["text"] and a["refs"] == r["refs"]


def test_model_moi_tach_biet_khong_dung_lai_ma_cu(say):
    assert say("LG T2512VBTB IE")["can_follow"]
    r = say("máy khác của mẹ em T2313VSAB")
    assert r["status"] == "ask_detail" and not r["refs"]


def test_de_nghi_pin_khong_suy_ra_loi_cam_bien(say):
    a = say("máy lạnh Daikin hết pin")
    b = say("Đổi pin thế nào?")
    assert all("C4" not in r["text"] and not r["danger"] for r in [a, b])
    assert "pin" in b["text"] and b["refs"]
