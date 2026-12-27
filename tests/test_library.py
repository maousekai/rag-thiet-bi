from src.answer import Assistant


def test_tim_muc_luc():
    a = Assistant()
    r = a.pages("LG Khóa trẻ em")
    assert r.status == "pages" and any(
        b == "lg" and p in (24, 25) for b, p in r.sources
    )
    assert all(b == "lg" for b, p in r.sources)


def test_loc_trang():
    a = Assistant()
    assert a.pages("Samsung có khói").status == "emergency"
    assert a.pages("vệ sinh máy giặt").status == "ask_brand"
    assert a.pages("mở máy sửa bo mạch LG").status == "stop"
    assert a.pages("vệ sinh máy giặt", "LG", "WA14CG5886").status == "not_found"
    assert a.pages("Panasonic H19").danger == 1
    assert a.pages("LG trả tiền điện").status == "not_found"
