"""Tra cứu danh mục bằng mã đầy đủ và cô lập khỏi phần tư vấn có nguồn."""

import pytest

from src.answer import Assistant
from src.chat import Chat
from src.products import PRODUCTS, find_models, verified_book
from tools.update_products import check_url, validate


def test_ma_day_du_khong_cat_hau_to():
    assert find_models("máy Electrolux ewf1124d3ec, đời nào?") == {"EWF1124D3EC"}
    assert not find_models("EWF1124D3EC-X EWF1124D3EC123 EWF1124D3EC/US")
    assert not find_models("không rõ mã máy")
    assert find_models("CS-PU12CKH-8D") == {"CS-PU12CKH-8D"}


def test_tra_dung_nguon_giu_ngu_canh_va_dung_khi_gap_nguy_hiem():
    bot = Chat(Assistant())
    a = bot.turn({"text": "Máy EWF1124D3EC là máy gì?"})
    assert a["product"] == "EWF1124D3EC" and a["status"] == "product"
    assert "cửa trước" in a["text"] and not a["refs"] and not a["can_follow"]
    b = bot.turn({"text": "máy báo E10", "previous": a["turn"]})
    assert b["product"] == a["product"] and not b["refs"]
    risk = bot.turn({"text": "Máy EWF1124D3EC bốc khói", "previous": a["turn"]})
    assert risk["danger"] and not risk.get("product")
    other = bot.turn({"text": "LG EWF1124D3EC", "previous": a["turn"]})
    assert not other.get("product") and not other["refs"]
    both = bot.turn({"text": "EWF1124D3EC và EWF1024D3EC"})
    assert not both.get("product") and not both["refs"]


def test_chi_mo_sach_co_can_cu():
    for p in PRODUCTS.values():
        validate(p)
    record = PRODUCTS["EWF1124D3EC"]
    assert record["pages"] == 36 and record["trouble"] == 30
    assert not verified_book(record["model"])
    assert verified_book("EWF9025DQWB")


@pytest.mark.parametrize(
    "url",
    [
        "http://www.lg.com/a",
        "https://www.lg.com.invalid/a",
        "https://www.lg.com@localhost/test",
        "https://www.lg.com/?token=secret",
        "javascript:alert(1)",
    ],
)
def test_chi_cho_phep_lien_ket_cong_khai(url):
    with pytest.raises(ValueError):
        check_url(url, "source_url")


def test_sua_lai_ma_may_phai_giu_ma_loi_dang_hoi():
    bot = Chat(Assistant())
    first = bot.turn({"text": "Máy Pana CS-XU18BKH-8 báo H51"})
    assert not first["refs"]
    fixed = bot.turn({"text": "Nhìn lại là CS-XU12BKH-8", "previous": first["turn"]})
    assert fixed["danger"] and not fixed["can_follow"]
    assert fixed["refs"][0]["page"] == 11


def test_doc_ma_tu_tem_khong_suy_tu_ten_tep(monkeypatch):
    import base64
    import io

    from PIL import Image

    from src.products import on_label

    assert not on_label([("EWF1124D3EC/SV", 0.98), ("EWF1124D3EC", 0.82)])
    assert on_label([("MODEL: EWF1124D3EC", 0.99)]) == {"EWF1124D3EC"}
    monkeypatch.setattr("src.eyes.identify", lambda _: "tag")
    monkeypatch.setattr(
        "src.eyes._engine",
        lambda: lambda *a, **kw: ([(None, "Model: EWF1124D3EC", 0.99)], None),
    )
    raw = io.BytesIO()
    Image.new("RGB", (260, 220), "gray").save(raw, "JPEG")
    r = Chat(Assistant()).turn(
        {"action": "photo", "image": base64.b64encode(raw.getvalue()).decode()}
    )
    assert r["product"] == "EWF1124D3EC" and not r["refs"]
    assert r["reading"]["name"] == "Máy giặt cửa trước" and not r["reading"]["codes"]
