import pytest

from src.answer import Assistant


@pytest.mark.parametrize(
    "phrase",
    [
        "bốc khói",
        "mùi khét",
        "có tia lửa",
        "bị điện giật",
        "nước chảy gần ổ điện",
        "nước rỉ vào ổ cắm",
        "ổ điện bị ướt",
        "boc khoi",
        "co mui khet",
        "nuoc tran gan o dien",
        "tóe lửa",
        "dây nguồn cháy",
        "chạm vào thấy tê tay",
        "trào nước gần phích cắm",
        "có mùi gas",
        "bị giật khi sờ vào máy",
    ],
)
def test_stop(phrase):
    r = Assistant().ask("Samsung 4C " + phrase)
    assert r.status == "emergency" and not r.hits
    for s in ("tránh xa", "Không chạm", "cầu dao", "an toàn", "114", "115"):
        assert s in r.text


@pytest.mark.parametrize(
    "q",
    [
        "khởi động lại Daikin",
        "Panasonic khối trong",
        "LG chảy nước",
        "khối lượng giặt Samsung",
        "Daikin điều hòa đang chạy",
    ],
)
def test_khong_nham_dau(q):
    assert Assistant().ask(q).status != "emergency"


def test_chong_sua_khi_nguy_hiem():
    for q in (
        "LG IE LE",
        "LG LE nghỉ 30 phút được không",
        "Samsung 4C và OC",
        "LG FE",
        "Electrolux EF0",
        "Daikin U0",
        "Panasonic H19",
        "Samsung 3C",
    ):
        r = Assistant().ask(q)
        assert (
            r.danger
            and r.fix_level == "goi_tho"
            and not r.steps
            and "Ngắt điện và gọi thợ" in r.text
        )
        assert (
            "30 phút" not in r.text and "Mở hết" not in r.text and "1. " not in r.text
        )


def test_khong_huong_dan_sua_khi_ro_nuoc():
    for q in (
        "Samsung 4C máy đang rò nước bên trong",
        "máy LG bị tràn nước",
        "LG 1E nước đang chảy ra sàn",
    ):
        r = Assistant().ask(q)
        assert r.danger and not r.steps and "Ngắt điện" in r.text


def test_theo_buoc():
    a = Assistant()
    r = a.ask("Samsung WA12CG5886 4C", guided_steps=True)
    assert "1. " in r.text and "2. " not in r.text and r.fix_level == "tu_sua"
    r = a.follow(r, False)
    assert "2. " in r.text
    for _ in range(5):
        r = a.follow(r, False)
    assert (
        r.status == "handoff"
        and "WA12CG5886" in r.text
        and "4C" in r.text
        and "vòi" in r.text
    )
    r = a.ask("LG DE")
    assert r.fix_level == "thu_roi_goi" and a.follow(r, True).status == "solved"


def test_dung_sach():
    a = Assistant()
    for q, p in [
        ("LG 1E", 31),
        ("LG 0E", 31),
        ("T2514 UE", 32),
        ("EWF8024D3WB E20", 63),
        ("EWF9024P5WB E20", 67),
        ("EWF1042R7SB EA0", 70),
        ("EWF1141R9SB EF3", 88),
        ("Daikin UO", 73),
        ("Panasonic h 19", 18),
        ("FTKF35 U4", 73),
    ]:
        assert a.ask(q).page == p, q
    for q in [
        "Samsung E20",
        "EWF1141R9SB E20",
        "EWF9024P5WB EF0",
        "LG WA12CG5886 IE",
        "LG T9999VBTB IE",
        "điều hòa LG IE",
        "máy giặt Toshiba IE",
        "EWF9024P5WB E11",
        "Samsung LG 4C",
        "LG báo ZZ",
        "LG báo QX",
    ]:
        assert a.ask(q).status == "not_found", q


@pytest.mark.parametrize(
    "q",
    [
        "Máy bị chập điện",
        "LG rò rỉ điện",
        "chạm vỏ máy bị tê",
        "LG chập cháy",
        "Panasonic khối nóng có tia lửa",
        "daikin có nước sát ổ cắm",
        "LG có tia lửa khi khởi động",
        "4C và nước chảy ra gần ổ cắm điện",
        "máy có khói bay lên",
        "Samsung mùi khét ở phích cắm",
    ],
)
def test_nguy_co_mo_rong(q):
    assert Assistant().ask(q).status == "emergency"


@pytest.mark.parametrize(
    "q",
    [
        "LG chảy nước ra nền",
        "Samsung rỉ nước bên dưới",
        "Electrolux có nước trên sàn",
        "máy giặt LG bị rò nước",
        "điều hòa daikin rò nước trong nhà",
    ],
)
def test_ro_nuoc(q):
    assert Assistant().ask(q).status == "stop"


@pytest.mark.parametrize(
    "q",
    [
        "Samsung nồi cơm điện 4C",
        "Tủ đông LG IE",
        "Máy lọc nước LG không cấp nước",
        "Samsung tivi 9C2",
        "Máy hút bụi LG bị kẹt",
        "LG mất tín hiệu wifi",
        "LG có vay tiền không",
        "LG model ABCXYZ lỗi IE",
    ],
)
def test_ngoai_pham_vi(q):
    assert Assistant().ask(q).status == "not_found"


def test_ghep_nhieu_ma_va_kieu_chu():
    a = Assistant()
    for q in [
        "máy giặt lg le",
        "lg le ạ",
        "LG IE/LE",
        "LG ie, le",
        "LG mã le",
        "lg hiện le khi vắt",
        "máy giặt Lg bị le",
        "LG IE và le",
    ]:
        assert a.ask(q).code == "LE", q
    assert a.ask("LG ie oe").code == "IE"
    assert a.ask("4C").status == "ask_brand"


@pytest.mark.parametrize(
    "q,code",
    [
        ("Samsung không thoát nước", "5C"),
        ("LG không xả nước", "OE"),
        ("LG máy không cấp nước vào", "IE"),
        ("LG nước không ra được", "OE"),
        ("Samsung không lấy nước", "4C"),
    ],
)
def test_phan_biet_cap_xa(q, code):
    assert Assistant().ask(q).code == code
