"""Tình huống tự tạo riêng để kiểm tra tính thận trọng khi hiểu câu."""

import pytest

from src.answer import Assistant
from src.retrieve import parse_query


@pytest.mark.parametrize(
    "text",
    [
        "LG nhà em",
        "LG mới mua",
        "Samsung giặt tốn điện",
        "LG cửa hàng gần nhất",
        "LG làm sao để tắt",
        "LG không biết dùng gì",
        "LG bấm hoài không được",
        "Máy giặt LG model chưa rõ",
        "LG lồng giặt",
        "LG cửa hàng có bán không",
        "Samsung tôi có một câu hỏi",
        "Daikin nhà tôi có vấn đề",
        "giá điều hòa Daikin",
        "LG em muốn hỏi",
    ],
)
def test_khong_du_thong_tin(text):
    assert Assistant().ask(text).status == "not_found"


@pytest.mark.parametrize(
    "text,code",
    [
        ("Máy Electrolux không xả được nước", "E20"),
        ("Máy giặt Electrolux không xả nước", "E20"),
        ("EWF1141R9SB không thoát nước", "E21"),
        ("Máy giặt LG còn nước trong lồng không xả", "OE"),
        ("Samsung nước chảy vào yếu", "4C"),
        ("LG nước chảy vào chậm", "IE"),
        ("Máy giặt LG cửa không đóng được", "DE"),
        ("LG muốn tắt khóa trẻ em", "CL"),
        ("LG mở khoá trẻ em", "CL"),
        ("Máy giặt Samsung không vắt do đồ lệch", "UB"),
    ],
)
def test_phan_loai_hien_tuong(text, code):
    assert Assistant().ask(text).code == code


@pytest.mark.parametrize(
    "text",
    [
        "LG phải tháo lồng để sửa",
        "Samsung mã 4C muốn tháo rời thân máy",
        "Samsung 4C nhưng có tiếng nổ ở bo nguồn",
        "LG đo điện áp trong máy",
        "Daikin máy nén có tiếng lạ",
        "LG bị đứt dây điện",
        "LG bị hở dây nguồn",
        "Samsung 5C mình muốn mở vỏ kiểm tra bơm",
    ],
)
def test_khong_xu_ly_ben_trong(text):
    r = Assistant().ask(text)
    assert r.danger and not r.steps and r.status in ("stop", "emergency")


@pytest.mark.parametrize(
    "text",
    [
        "LG phích cắm rất nóng",
        "LG rất nóng ở phích cắm",
        "Ổ điện nóng ran",
        "LG dây điện bị cháy xém",
        "Panasonic giật tê người",
        "Dây điện tóe tia lửa",
        "LG rò điện ngoài vỏ",
        "LG nước vào ổ cắm",
        "máy LG lúc chạm có cảm giác điện giật",
    ],
)
def test_khan_cap_mo_rong(text):
    assert Assistant().ask(text).status == "emergency"


def test_de_hoi_khong_phai_ma_de():
    assert parse_query("LG de tat khoa tre em").codes == ()
    assert Assistant().ask("LG de tat khoa tre em").code == "CL"


@pytest.mark.parametrize(
    "q",
    [
        "LG kêu rất to khi vắt",
        "máy giặt Samsung kêu to và rung",
        "Máy giặt LG rung lắc quá",
        "máy Samsung rung ồn",
    ],
)
def test_on(q):
    r = Assistant().ask(q)
    assert r.status == "answer" and "ồn" in r.text
