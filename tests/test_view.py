from src.answer import Assistant
from src.view import EMPTY, show


def test_thao_tac_chi_hien_khi_cho_phan_hoi():
    a = Assistant()
    r = a.ask("LG T2512VBTB DE")
    s = show(r)
    assert 'class="fup"' in s and "T2512VBTB · trang 31" in s
    assert 'class="fup"' not in EMPTY
    for other in [
        a.follow(r, True),
        a.follow(r, False),
        a.ask("LG LE"),
        a.ask("LG bốc khói"),
        a.ask("Samsung XYZ9"),
    ]:
        assert 'class="fup"' not in show(other)


def test_khong_nhan_nham_sach_tren_bia():
    r = Assistant().ask("EWF8025DGWA E20")
    s = show(r)
    assert "EWF7525DGWA" in s and "EWF8025DGWA" in s and "Xác nhận model" in s
