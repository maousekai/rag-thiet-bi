import unicodedata
from collections import Counter

from PIL import Image

from src.answer import Assistant
from src.base import BOOKS, DATA, MODELS, chunks, read
from src.retrieve import parse_query


def test_nguon_duy_nhat():
    assert len({b["sha256"] for b in BOOKS.values()}) == len(BOOKS) == 10
    assert len(MODELS) == 36
    codes = read("error_codes")
    assert len({(r["brand"], r["device"], r["code"]) for r in codes}) == len(codes)
    assert all(x["verified"] == "1" and x["action"] and x["meaning"] for x in codes)
    assert all(x["fix_level"] == "goi_tho" for x in codes if int(x["danger"]))
    assert {x["fix_level"] for x in codes} == {"tu_sua", "thu_roi_goi", "goi_tho"}
    assert len(read("sources")) == len([d for d in chunks() if d["kind"] == "code"])
    for r in read("sources"):
        b = BOOKS[r["book"]]
        assert r["verified"] == "1" and r["page"] in b["error_pages"].split()
        assert all(1 <= int(p) <= int(b["pages"]) for p in r["other_pages"].split())


def test_toan_bo_ma_theo_model():
    a = Assistant()
    for ref in read("sources"):
        for model in BOOKS[ref["book"]]["models"].split():
            q = f"{model} báo {ref['code']}"
            r = a.ask(q)
            assert (r.status, r.code, r.book, r.page) == (
                "answer",
                ref["code"],
                ref["book"],
                int(ref["page"]),
            ), q
            if r.danger:
                assert "Ngắt điện và gọi thợ hoặc trung tâm bảo hành" in r.text
                assert not r.steps and r.fix_level == "goi_tho"
            assert r.text.endswith(f"trang {ref['page']}]")


def test_nfc_va_phan_doan():
    for file in [*DATA.glob("*.csv"), DATA / "chunks.jsonl"]:
        assert unicodedata.is_normalized("NFC", file.read_text("utf-8-sig")), file
    docs = chunks()
    assert len(docs) == len({d["id"] for d in docs})
    for d in docs:
        m = BOOKS[d["book"]]
        assert d["brand"] == m["brand"] and d["models"] == m["models"]
        if d["kind"] == "manual":
            assert 300 <= len(d["text"].split()) <= 500
            assert min(d["pages"]) >= int(m["first"]) and max(d["pages"]) <= int(
                m["last"]
            )
            assert d["section"] and [int(x) for x in d["offsets"]] == d["pages"]
    assert (
        Assistant().ask(unicodedata.normalize("NFD", "Điều hoà Panasonic H 11")).code
        == "H11"
    )


def test_du_lieu_danh_gia():
    qs = read("questions")
    assert len({q["question"] for q in qs}) == 100
    assert Counter(q["split"] for q in qs) == {"dev": 30, "test": 70}
    assert Counter(q["category"] for q in qs) == {
        "code": 50,
        "symptom": 20,
        "missing": 15,
        "outside": 15,
    }
    photos = read("images")
    assert len(photos) == 40 and all(x["synthetic"] == "1" for x in photos)
    for x in photos:
        with Image.open(DATA / x["file"]) as im:
            im.verify()


def test_phan_biet_so_va_chu():
    assert parse_query("1E").codes == ("1E",)
    assert parse_query("LG 1E").codes == ("IE",)
    assert parse_query("LG 0C").codes == ("0C",)
    assert parse_query("LG IE, LE, IE").codes == ("IE", "LE")
