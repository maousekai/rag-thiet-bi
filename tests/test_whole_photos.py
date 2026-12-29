"""Từ một ảnh rộng đến câu trả lời có nguồn qua chính luồng web."""

import base64
from io import BytesIO

import pytest
from PIL import Image

from src.answer import Assistant
from src.chat import Chat


def photo():
    p = BytesIO()
    Image.new("RGB", (320, 240), (160, 162, 166)).save(p, "JPEG")
    return base64.b64encode(p.getvalue()).decode()


@pytest.fixture
def see(monkeypatch):
    def view(scene, **values):
        monkeypatch.setattr("src.eyes.identify", lambda im: scene)
        monkeypatch.setattr("src.eyes.inspect_text", lambda im: values)
        return Chat(Assistant())

    return view


@pytest.mark.parametrize(
    "scene,word",
    [
        ("washer_top", "cửa trên"),
        ("washer_front", "cửa trước"),
        ("washer", "máy giặt"),
        ("ac", "điều hòa"),
        ("remote", "điều khiển"),
    ],
)
def test_hieu_anh_toan_may_khong_ep_ra_ma(see, scene, word):
    bot = see(scene)
    r = bot.turn({"action": "photo", "image": photo()})
    assert r["status"] == "pending" and r["reading"]["scene"] == scene
    assert word in r["text"].lower() and not r["refs"] and not r["can_follow"]
    assert r["reading"]["codes"] == [] and not r["reading"]["model"]
    assert (
        bot.turn(
            {"previous": r["turn"], "action": "confirm", "brand": "LG", "codes": "IE"}
        )["status"]
        == "pending"
    )


def test_go_brand_roi_ma_giu_cua_truoc(see):
    bot = see("washer_front", brand="LG")
    a = bot.turn({"action": "photo", "image": photo()})
    assert "LG" in a["text"]
    b = bot.turn({"text": "LG đúng rồi", "previous": a["turn"]})
    assert b["status"] == "ask_detail"
    c = bot.turn({"text": "mình muốn vắt riêng", "previous": b["turn"]})
    assert "T251" not in c["text"] and c["status"] in {"guide", "ask_model"}
    d = bot.turn({"previous": a["turn"], "text": "máy báo IE"})
    assert d["status"] == "ask_brand" and not d["refs"]


def test_anh_dong_ho_va_phan_loai_ngoai_pham_vi(see):
    r = see("other", brand="LG", code=["22"]).turn(
        {"action": "photo", "image": photo()}
    )
    assert not r["reading"]["codes"] and "máy giặt" in r["text"] and not r["refs"]


def test_anh_chup_tiep_theo_sau_khi_neu_hang(see):
    bot = see("washer_top")
    m = bot.turn({"text": "Nhà mình dùng Samsung"})
    a = bot.turn({"action": "photo", "previous": m["turn"], "image": photo()})
    assert "cửa trên" in a["text"] and "Samsung" in a["text"]
    b = bot.turn({"text": "đang báo 4C", "previous": a["turn"]})
    assert b["can_follow"] and b["refs"][0]["page"] == 47
    ask = bot.turn({"text": "máy khác đang báo 4C", "previous": a["turn"]})
    assert ask["status"] == "ask_brand"


def test_nhan_dien_mau_thuan_thiet_bi(see):
    r = see("ac").turn({"action": "photo", "text": "máy giặt", "image": photo()})
    assert r["reading"]["status"] == "conflict" and not r["can_follow"]


class Eye:
    def see(self, im):
        return {"brand": "LG", "code": ["DE"], "model": "FV1410S4P", "quality": "clear"}


def test_tu_anh_doi_xac_nhan_voi_sach_bo_sung():
    bot = Chat(Assistant(llm=Eye()))
    a = bot.turn({"action": "sample"})
    assert a["reading"]["model"] == "FV1410S4P" and a["status"] == "pending"
    b = bot.turn(
        {"action": "confirm", "brand": "LG", "codes": "DE", "previous": a["turn"]}
    )
    assert b["danger"] and b["refs"][0]["page"] == 41 and not b["can_follow"]
    c = bot.turn({"action": "sample", "text": "máy FV1410S4P lỗi dE"})
    assert c["danger"] and c["reading"] is None


def test_nhap_lai_hang_chua_co_nghia_xac_nhan():
    bot = Chat(Assistant(llm=Eye()))
    a = bot.turn({"action": "sample"})
    b = bot.turn({"text": "LG ạ", "previous": a["turn"]})
    assert (
        b["status"] == "pending" and b["reading"]["codes"] == ["DE"] and not b["refs"]
    )


def test_mau_thuan_giua_tem_moi_va_hang():
    bot = Chat(Assistant(llm=Eye()))
    r = bot.turn({"action": "sample", "brand": "Samsung"})
    assert r["reading"]["status"] == "conflict" and not r["refs"]


def test_anh_co_loi_nhan_giu_noi_dung_khi_bo_sung_hang(see):
    bot = see("washer_top")
    a = bot.turn(
        {
            "action": "photo",
            "text": "giặt xong mà nước vẫn còn đầy trong lồng",
            "image": photo(),
        }
    )
    assert a["status"] == "pending" and not a["refs"]
    b = bot.turn({"text": "Samsung", "previous": a["turn"]})
    assert b["refs"] and "xả" in b["text"]


def test_dung_roi_chi_xac_nhan_ten_may(see):
    bot = see("washer_front", brand="LG", model="FV1410S4P")
    a = bot.turn({"action": "photo", "image": photo()})
    b = bot.turn({"previous": a["turn"], "text": "đúng rồi bạn"})
    assert b["status"] == "ask_detail" and "FV1410S4P" in b["text"]
    assert "Thêm đồ giặt" in bot.turn({"text": "CL", "previous": b["turn"]})["text"]


def test_so_tu_loi_nhan_khong_nhan_la_doc_tu_anh(see):
    bot = see("washer_front", brand="LG")
    r = bot.turn({"action": "photo", "image": photo(), "text": "máy báo IE"})
    assert "IE" in r["text"] and "bạn nhập" in r["text"].lower()
    assert "đọc được “IE”" not in r["text"]
    assert not r["can_follow"] and not r["refs"]


def test_anh_biet_dung_model_nhung_van_phai_cho_xac_nhan(monkeypatch):
    monkeypatch.setattr(
        "src.panel.evidence",
        lambda pic, llm: (
            "washer_front",
            {"brand": "LG", "model": "FV1410S4P", "code": ["DE"]},
            [10, 20, 300, 400],
            ["DE"],
        ),
    )
    bot = Chat(Assistant())
    a = bot.turn({"action": "photo", "image": photo()})
    assert a["status"] == "pending" and not a["refs"]
    b = bot.turn(
        {"action": "confirm", "previous": a["turn"], "brand": "LG", "codes": "IE"}
    )
    assert b["danger"] and not b["can_follow"]


def test_anh_bang_dieu_khien_doc_cung_vung_khi_kiem_tra_ky(monkeypatch):
    monkeypatch.setattr(
        "src.panel.evidence",
        lambda pic, llm: ("panel", {"code": ["IE"]}, [100, 100, 600, 600], ["1E"]),
    )

    class Zoom:
        def see(self, pic):
            assert pic.width < pic.height * 1.5 and pic.width < 320
            return {"code": ["IE"]}

    bot = Chat(Assistant(llm=Zoom()))
    a = bot.turn({"action": "photo", "image": photo(), "effort": "careful"})
    assert a["method"] == "photo_checked" and a["reading"]["codes"] == ["IE"]


def test_anh_tam_ngung_khi_may_khac_nhau(see):
    bot = see("washer_front", brand="Samsung")
    a = bot.turn({"action": "photo", "text": "LG cửa trước", "image": photo()})
    assert a["reading"]["status"] == "conflict" and not a["refs"]


@pytest.mark.parametrize("a,b", [("IE", "1E"), ("OE", "0E")])
def test_doi_chieu_cung_hinh_cua_man_bay_doan(a, b):
    from src.eyes import Photo
    from src.panel import compare_scans
    from src.vision import Reading

    raw = Photo("ask_brand", "", codes=[a], glyphs=[b])
    other = Reading("ask_brand", "", codes=[b])
    result, method = compare_scans(raw, other)
    assert result.codes == [a] and method == "same_segments"
    assert a in result.message and b in result.message


def test_de_nguoi_dung_chon_khi_hai_cach_doc_khac_nhau(monkeypatch):
    class Camera:
        def see(self, im):
            return {"code": ["LE"]}

    monkeypatch.setattr(
        "src.panel.evidence",
        lambda *args: ("panel", {"code": ["IE"]}, [30, 40, 700, 950], ["1E"]),
    )
    bot = Chat(Assistant(llm=Camera()))
    ans = bot.turn({"action": "photo", "effort": "careful", "image": photo()})
    scan = ans["reading"]
    assert scan["status"] == "uncertain" and scan["alternatives"]
    assert scan["options"] == ["IE", "LE"] and not scan["codes"] and not ans["refs"]
    ans2 = bot.turn(
        {"action": "confirm", "previous": ans["turn"], "brand": "LG", "codes": "IE"}
    )
    assert ans2["danger"] and not ans2["can_follow"] and not ans2["refs"]


def test_mot_anh_co_ten_thiet_bi_truoc_khi_biet_hang_va_ma_may(see):
    bot = see("washer_front")
    a = bot.turn({"action": "photo", "image": photo(), "text": "Đây là máy gì ạ?"})
    assert a["reading"]["name"] == "Máy giặt cửa trước"
    assert "chụp gần" not in a["text"].lower() and "chưa đọc" not in a["text"].lower()
    assert not a["reading"]["codes"] and not a["model"] and not a["refs"]
    b = bot.turn({"text": "Mình không biết model", "previous": a["turn"]})
    assert "cửa trước" in b["text"] and "hãng" in b["text"]
    assert "model" not in b["text"].lower()
    c = bot.turn({"text": "LG", "previous": b["turn"]})
    assert c["status"] == "ask_detail" and "cửa trước" in c["text"]


def test_chon_ten_thiet_bi_khong_can_hang_va_doi_kieu_cua():
    bot = Chat(Assistant())
    first = bot.turn({"text": "máy giặt này là loại nào", "appliance": "washer_top"})
    assert "cửa trên" in first["text"] and not first["refs"]
    answer = bot.turn({"text": "Samsung báo 4C", "previous": first["turn"]})
    assert answer["refs"] and answer["refs"][0]["page"] == 47
    conflict = bot.turn({"text": "4C", "brand": "Samsung", "appliance": "ac"})
    assert not conflict["refs"] and not conflict["can_follow"]
    with pytest.raises(ValueError):
        bot.turn({"text": "4C", "appliance": "lạ"})


def test_chon_sai_ten_thiet_bi_roi_gui_anh(see):
    bot = see("washer_front")
    for wrong in ("ac", "washer_top"):
        r = bot.turn({"action": "photo", "appliance": wrong, "image": photo()})
        assert r["reading"]["status"] == "conflict" and not r["refs"]
        assert "cửa trước" in r["text"] and not r["can_follow"]
    assert bot.turn({"text": "có mùi khét", "appliance": "ac", "brand": "LG"})["danger"]


def test_he_thong_web_dung_cung_ten_thiet_bi():
    from src.app import settings

    conf = settings("bm25", "none")
    assert conf["appliances"]["washer_top"] == "Máy giặt cửa trên"
    assert conf["kinds"]["Samsung"] == "washer"
    assert conf["kinds"]["Daikin"] == "ac"
    assert set(conf["forms"]) == {m for items in conf["models"].values() for m in items}
