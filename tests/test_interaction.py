from PIL import Image

from src.answer import Assistant
from src.interaction import Interaction
from src.vision import assess


class Broken:
    def choose(self, *a):
        raise RuntimeError("dịch vụ ngừng")

    def see(self, im):
        raise RuntimeError("dịch vụ ngừng")


def test_ngoai_tuyen_khi_mat_api():
    ui = Interaction(Assistant(llm=Broken()))
    r = ui.lookup("Máy giặt Samsung 4C")
    assert r.steps and "trang 47" in r.text and r.method == "offline"
    assert "dịch vụ ngừng" not in r.text
    x, r = ui.read(Image.new("RGB", (100, 50)), "LG", "")
    assert not x and "đọc ảnh" in r.text


def test_nhay_co_nguon():
    ui = Interaction(Assistant())
    assert ui.lookup("Panasonic có đèn nháy").sources == [("panasonic", 18)]
    assert ui.blink("Daikin").sources == [("daikin", 73)]
    assert ui.lookup("LG có đèn nháy").status == "blink"
    assert ui.lookup("LG có đèn nháy LE").danger


def test_uu_tien_dung_tat_ca_loi_vao():
    ui = Interaction(Assistant(llm=Broken()))
    x = assess({"brand": "LG", "code": "IE"})
    r = Assistant().ask("LG IE", guided_steps=True)
    for result in (
        ui.blink("Daikin", "có khói"),
        ui.lookup("LG IE", "LG", "có khói"),
        ui.read(None, "LG", "có khói")[1],
        ui.commit(x, "LG", "", "IE", "có khói"),
        ui.commit(x, "LG", "", "có khói", ""),
        ui.commit(x, "LG", "có khói", "IE", ""),
        ui.advance(r, False, "có khói"),
        ui.pages("CL", "LG", "có khói"),
    ):
        assert result.status == "emergency" and not result.steps


def test_thu_anh_theo_buoc():
    ui = Interaction(Assistant())
    x = assess({"brand": "LG", "code": "IE", "model": "T2511VBTB"})
    assert ui.commit(None, "LG", "", "IE", "").status == "pending"
    r = ui.commit(x, "LG", "T2511VBTB", "1E", "")
    assert r.status == "answer" and r.code == "IE" and r.completed == 1
    assert ui.advance(r, False).completed == 2
    assert ui.advance(r, True).status == "solved"
    assert ui.commit(x, "LG", "T2511VBTB", "IE, LE", "").danger
