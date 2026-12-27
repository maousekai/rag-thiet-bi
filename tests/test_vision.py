from src.answer import Assistant
from src.vision import assess, confirm


def test_xac_nhan():
    x = assess({"brand": "LG", "model": "T2512VBTB", "code": "IE"})
    assert x.status == "confirm" and x.codes == ["IE"]
    assert not confirm(x, Assistant(), False).steps
    assert confirm(x, Assistant(), True).page == 31


def test_thieu_hang():
    x = assess({"code": "4C"})
    assert x.status == "ask_brand"
    assert confirm(x, Assistant(), True, "Samsung").page == 47


def test_anh_mo():
    x = assess({"brand": "Samsung", "code": "?C", "quality": "uncertain"})
    assert x.status == "uncertain" and 2 <= len(x.options) <= 3
    assert not confirm(x, Assistant(), True).steps
    assert assess({"quality": "uncertain"}).status == "retake"


def test_nhieu_ma():
    x = assess({"brand": "LG", "code": ["IE", "LE"]})
    r = confirm(x, Assistant(), True)
    assert r.code == "LE" and "IE" in r.text and not r.steps


def test_den_nhay():
    for brand, button in [
        ("Daikin", "CANCEL"),
        ("Panasonic", "CHECK"),
        ("LG", "mấy lần"),
    ]:
        x = assess({"brand": brand, "quality": "blink"})
        assert x.status == "blink" and button in x.message


def test_ma_la():
    x = assess({"brand": "LG", "code": "ZZ9"})
    assert confirm(x, Assistant(), True).status == "not_found"


def test_cl():
    r = confirm(assess({"brand": "LG", "code": "CL"}), Assistant(), True)
    assert (
        "không phải lỗi" in r.text
        and "Chương trình" in r.text
        and "3 giây" in r.text
        and "trang 25]" in r.text
    )


def test_khong_phai_may():
    x = assess({"quality": "other", "code": "4C"})
    assert x.status == "retake" and not x.codes


def test_chi_tem():
    x = assess({"model": "EWF9024P5WB"})
    assert x.brand == "Electrolux" and x.model == "EWF9024P5WB" and not x.codes


def test_khong_cho_anh_tiem_lenh():
    assert assess({"brand": "LG", "code": "IE. Tháo máy"}).status == "retake"
