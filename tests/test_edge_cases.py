import pytest

from src.answer import Assistant
from src.retrieve import leak, parse_query
from src.vision import assess, confirm


@pytest.mark.parametrize(
    "phrase",
    [
        "LG không chảy nước",
        "Máy giặt Samsung không chảy nước vào lồng",
        "máy giặt LG ko chảy nước vào",
    ],
)
def test_khong_chay_khac_ro_nuoc(phrase):
    assert not leak(phrase)
    if "vào" in phrase:
        assert Assistant().ask(phrase).code in {"4C", "IE"}


@pytest.mark.parametrize(
    "phrase",
    [
        "Máy LG không chảy nước vào lồng, nhưng nước rò dưới sàn",
        "Máy Samsung 4C chảy nước xuống nền",
        "Daikin nước đang nhỏ ra sàn",
        "Samsung nước đang rỉ từ đáy",
    ],
)
def test_ro_co_them_dau_hieu(phrase):
    assert Assistant().ask(phrase).status == "stop"


@pytest.mark.parametrize(
    "phrase",
    [
        "Samsung 4C máy bị giật điện",
        "máy LG sờ vỏ bị điện giật",
        "Máy giặt IE gần ổ cắm bị ướt",
        "điều hòa LG cháy khét",
    ],
)
def test_dung_khan(phrase):
    assert Assistant().ask(phrase).status == "emergency"


@pytest.mark.parametrize("code", ["ZZ9", "XYZ", "99", "E88"])
def test_ma_chua_biet_khong_bi_bo_qua(code):
    reading = assess({"brand": "LG", "code": ["IE", code]})
    r = confirm(reading, Assistant(), True)
    assert not r.steps and code in r.text


def test_khong_lan_ma_va_tu():
    assert parse_query("Samsung bị lỗi 4 C").codes == ("4C",)
    assert parse_query("LG mã lỗi 0E").codes == ("OE",)
    assert parse_query("LG báo lỗi dE").codes == ("DE",)
    assert not parse_query("LG de lam sach may thi sao").codes


def test_anh_trai_hang():
    x = assess({"brand": "Samsung", "code": "4C"}, "LG")
    assert x.status == "conflict" and not x.codes
    assert not confirm(x, Assistant(), True, "LG", ["IE"]).steps


def test_chua_doc_duoc_anh():
    for q in ["other", "blink"]:
        x = assess({"brand": "Samsung", "code": "4C", "quality": q})
        assert not confirm(x, Assistant(), True, "Samsung", ["4C"]).steps
