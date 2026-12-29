"""Tránh biến chữ in, số cân và nhiệt độ thành mã hoặc suy hãng từ kiểu máy."""

import pytest
from PIL import Image

from src import led
from src.panel import on_screen


def mark(c, x, y=62, h=30, score=0.91, scale=1):
    return led.Mark(c, x, y, h, h * 0.6, score, scale, 0.96)


def test_mot_net_khong_duoc_chen_chu_so(monkeypatch):
    m = [mark("1", 41, score=0.79), mark("U", 49, score=0.76), mark("B", 73)]
    assert led.lines(m)[0].text == "UB"


@pytest.mark.parametrize("word", ["77F", "40E", "18C", "20", "125", "88", "00L"])
def test_nhiet_do_khong_thanh_ma(monkeypatch, word):
    pic = Image.new("RGB", (320, 145), "white")
    monkeypatch.setattr(led, "contrast", lambda a, m: (180, 95, 233, 138))
    assert not led.read_marks(
        pic, [mark(c, 50 + i * 25, score=0.98) for i, c in enumerate(word)], "panel"
    )


def test_ky_tu_nho_tach_dong_phai_xuat_hien(monkeypatch):
    picture = Image.new("RGB", (350, 220))
    digits = [mark("1", 110), mark("1", 133)]
    monkeypatch.setattr(led, "session", lambda _: object())
    monkeypatch.setattr(led, "contrast", lambda a, m: (57, 12, 109, 28))
    monkeypatch.setattr(led, "locate", lambda *args: [])
    assert not led.read_marks(picture, digits, "remote")

    # Chữ ở ngay dưới dãy số phải có bằng chứng qua nhiều tỉ lệ.
    def letter(engine, gray, factor, level):
        return [mark("H", 59, 85, 12, scale=level)]

    monkeypatch.setattr(led, "locate", letter)
    assert led.read_marks(picture, digits, "remote")[0].text == "H11"
    assert not led.read_marks(picture, digits, "panel")


def test_nhan_ra_loai_may_ke_ca_khi_thieu_sach(monkeypatch):
    monkeypatch.setattr(
        "src.panel.evidence",
        lambda im, llm: ("washer_front", {"brand": "Panasonic", "code": []}, [], []),
    )
    r = on_screen(Image.new("RGB", (40, 40)), None, "", "", "", enhanced=True)
    assert r.status == "retake" and r.scene == "washer_front" and r.device == "máy giặt"
    assert "Panasonic" in r.message and "chưa có" in r.message and not r.brand
    assert "máy giặt cửa trước" in r.message and not r.codes


def test_anh_mot_may_khong_duoc_gan_cho_loai_khac(monkeypatch):
    monkeypatch.setattr(
        "src.panel.evidence",
        lambda im, llm: ("washer_top", {"brand": "Panasonic", "code": ["H11"]}, [], []),
    )
    r = on_screen(Image.new("RGB", (40, 40)), None, "Panasonic", "", "", enhanced=True)
    assert r.status == "conflict" and not r.codes


def test_anh_chi_hien_gio_khong_lay_ma_o_chu_quang_cao(monkeypatch):
    from src import eyes

    class Wrong:
        def see(self, image):
            raise AssertionError("Chỉ thấy dãy số, không diễn giải chữ ở nền")

    monkeypatch.setattr(eyes, "identify", lambda im: "panel")
    monkeypatch.setattr(
        eyes, "inspect_text", lambda im: {"brand": "Electrolux", "code": ["E10"]}
    )
    monkeypatch.setattr(led, "contrast", lambda a, m: (180, 140, 255, 12))
    monkeypatch.setattr(
        led,
        "points",
        lambda pic: [
            mark(c, 50 + i * 24, score=0.99, scale=k)
            for k in [1, 2]
            for i, c in enumerate("015")
        ],
    )
    monkeypatch.setattr(led, "MODEL", __import__("pathlib").Path(__file__))
    result = on_screen(
        Image.new("RGB", (360, 220), "white"), Wrong(), "", "", "", enhanced=True
    )
    assert result.status == "retake" and not result.codes and result.region
    assert "thời gian" in result.message


def test_khong_cat_mat_ma_dung_khi_o_model_trong_giong_man_hinh(monkeypatch):
    from src import eyes

    monkeypatch.setattr(eyes, "identify", lambda im: "panel")
    monkeypatch.setattr(
        eyes, "display_signals", lambda im, scene: ([], False, [350, 799, 427, 870])
    )
    monkeypatch.setattr(
        eyes,
        "inspect_text",
        lambda im: {"brand": "LG", "model": "T2512VBTB", "code": ["DE"]},
    )

    class Partial:
        def see(self, image):
            return {"code": ["3TE"], "quality": "clear"}

    result = on_screen(
        Image.new("RGB", (840, 470)), Partial(), "", "", "", enhanced=True
    )
    assert (result.brand, result.model, result.codes) == ("LG", "T2512VBTB", ["DE"])
    assert result.status == "confirm" and not result.region


def test_ma_phu_khong_tu_cat_lay_ma_chinh(monkeypatch):
    from src import eyes

    monkeypatch.setattr(eyes, "identify", lambda im: "panel")
    monkeypatch.setattr(
        eyes, "inspect_text", lambda im: {"brand": "Daikin", "extended": "U4-01"}
    )
    monkeypatch.setattr(led, "points", lambda pic: [])
    result = on_screen(Image.new("RGB", (360, 220)), None, "", "", "", enhanced=True)
    assert "U4-01" in result.message and not result.codes and result.status == "retake"
