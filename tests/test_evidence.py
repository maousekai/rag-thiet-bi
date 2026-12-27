import pytest

from src.answer import Assistant
from src.llm import LLM


@pytest.mark.parametrize(
    "s",
    [
        '{"id":1,"page":48,"code":"4C","meaning":"Không có nước cấp vào"}',
        '{"id":1,"page":47,"code":"ZZ9","meaning":"Không có nước cấp vào"}',
        '{"id":1,"page":47,"code":"4C","meaning":"Nối tắt dây điện"}',
        "Tắt rào bảo vệ",
    ],
)
def test_kiem_chung_nguon(monkeypatch, s):
    monkeypatch.setenv("RAG_API_URL", "http://localhost:1234/v1")
    llm = LLM("api")
    monkeypatch.setattr(llm, "generate", lambda prompt: s)
    r = Assistant(llm=llm).ask("Samsung 4C")
    assert (
        r.method == "fallback"
        and "Không có nước cấp vào" in r.text
        and "Nối tắt" not in r.text
    )
    assert r.text.endswith("trang 47]")


def test_co_nguon_dung(monkeypatch):
    monkeypatch.setenv("RAG_API_URL", "http://localhost:1234/v1")
    llm = LLM("api")
    monkeypatch.setattr(
        llm,
        "generate",
        lambda prompt: (
            '{"id":1,"page":47,"code":"4C","meaning":"Không có nước cấp vào"}'
        ),
    )
    r = Assistant(llm=llm).ask("Samsung 4C")
    assert r.method == "llm_verified"


def test_nguy_hiem_khong_can_mo_hinh(monkeypatch):
    monkeypatch.setenv("RAG_API_URL", "http://localhost:1234/v1")
    llm = LLM("api")
    monkeypatch.setattr(
        llm, "generate", lambda prompt: pytest.fail("Không được gọi mô hình")
    )
    for q in [
        "LG LE",
        "Daikin U4",
        "Samsung có mùi khét, báo 4C",
        "LG IE nước gần ổ điện",
    ]:
        assert Assistant(llm=llm).ask(q).danger == 1


def test_tim_huong_dan_mo_khoa():
    r = Assistant().pages("LG khóa trẻ em")
    assert ("lg", 25) in r.sources
    assert ("lg", 28) not in r.sources
    assert ("lg", 29) not in r.sources


def test_cam_lam_khi_chua_ro_ma_con_lai():
    r = Assistant().ask("Samsung 4C và ZZ9")
    assert not r.steps and "Mở vòi" not in r.text
    assert "ZZ9" in r.text and "4C" in r.text


def test_ngat_khi_tinh_huong_trai_nguoc():
    assert Assistant().ask("LG chảy nước").status == "stop"
    assert Assistant().ask("Panasonic bị chảy nước ở khối trong").status == "stop"
    assert Assistant().ask("LG 1E nước không vào").code == "IE"
