from src.answer import Assistant


def test_cap_nuoc():
    r = Assistant().ask("Máy giặt Samsung báo 4C")
    assert r.status == "answer"
    assert r.code == "4C" and r.page == 47 and r.danger == 0
    assert "Không có nước cấp vào" in r.text and "trang 47]" in r.text


import pytest


@pytest.mark.parametrize(
    "q,code,meaning,page,danger",
    [
        ("Máy giặt Samsung báo 5C", "5C", "Nước không thoát ra ngoài", 47, 0),
        ("Máy giặt LG báo IE", "IE", "Lỗi đầu vào (nước)", 31, 0),
        ("Máy giặt LG báo UE", "UE", "Mất cân bằng", 32, 0),
        ("Máy giặt LG báo LE", "LE", "Động cơ bị khóa", 32, 1),
        (
            "Điều hòa Panasonic báo H 19",
            "H19",
            "Động cơ quạt khối trong nhà bị kẹt",
            18,
            1,
        ),
        ("Máy giặt Electrolux báo E20", "E20", "Máy không thể xả nước", 25, 0),
        (
            "Điều hòa Daikin báo U4",
            "U4",
            "Lỗi truyền tín hiệu giữa dàn nóng và dàn lạnh",
            73,
            1,
        ),
    ],
)
def test_ma_chuan(q, code, meaning, page, danger):
    r = Assistant().ask(q)
    assert (r.status, r.code, r.page, r.danger) == ("answer", code, page, danger)
    assert meaning in r.text and r.text.endswith(f"trang {page}]")
    if danger:
        assert "Ngắt điện và gọi thợ hoặc trung tâm bảo hành" in r.text


@pytest.mark.parametrize(
    "q,status",
    [("Máy giặt báo 4C", "ask_brand"), ("Máy giặt Samsung báo ZZ9", "not_found")],
)
def test_thieu_nguon(q, status):
    r = Assistant().ask(q)
    assert r.status == status and not r.book
