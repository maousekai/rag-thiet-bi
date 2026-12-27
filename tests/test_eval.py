from src.answer import Assistant
from src.evaluate import score


def test_khong_tinh_dung_chi_vi_dung_trang():
    q = {
        "expect": "answer",
        "book": "samsung",
        "page": 47,
        "code": "4C",
        "gold_keywords": "nước cấp",
        "danger": 0,
    }
    a = Assistant()
    r = a.ask("Samsung 5C")
    s = score(q, r)
    assert s["hit"] == 1 and s["correct"] == 0
    assert score(q, a.ask("LG IE"))["wrong_brand"] == 1
    assert score(q, a.ask("Samsung 4C"))["correct"] == 1
    r = a.ask("Samsung 4C")
    r.text = r.text.replace("trang 47]", "trang 48]")
    assert score(q, r)["correct"] == 0
