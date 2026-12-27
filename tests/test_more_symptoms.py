import pytest

from src.answer import Assistant


@pytest.mark.parametrize(
    "q,book,page",
    [
        ("Máy giặt LG không chạy", "lg", 34),
        ("LG máy giặt không hoạt động", "lg", 34),
        ("LG bột giặt còn dư trong ngăn", "lg", 34),
        ("Chu trình giặt LG kéo dài lâu", "lg", 35),
        ("LG quần áo bị ố màu", "lg", 35),
        ("Samsung đã bật nhưng không chạy", "samsung", 43),
        ("Samsung máy phát tiếng tách trước khi lấy nước", "samsung", 43),
        ("Samsung nắp máy bị khóa không mở được", "samsung", 45),
    ],
)
def test_hien_tuong_bo_sung(q, book, page):
    r = Assistant().ask(q)
    assert r.status == "answer" and r.page == page and r.book == book and not r.code


@pytest.mark.parametrize(
    "text",
    [
        "LG không lên nguồn",
        "Samsung mất điện bất thường",
        "LG làm cháy cầu chì",
        "Electrolux bị đứt dây",
        "LG nghe tiếng điện lẹt xẹt",
        "Daikin có mùi khét khi khởi động",
    ],
)
def test_khong_sua_dien(text):
    r = Assistant().ask(text)
    assert r.danger and not r.steps
