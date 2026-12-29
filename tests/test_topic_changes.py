"""Kiểm tra nội dung sau chuyển chủ đề, kể cả khi số trang không đổi."""

import pytest

from src.answer import Assistant
from src.chat import Chat


@pytest.fixture
def ask():
    chat = Chat(Assistant())
    previous = ""

    def send(message):
        nonlocal previous
        result = chat.turn({"text": message, "previous": previous})
        previous = result["turn"]
        return result

    return send


def test_bip_khac_khoa(ask):
    assert "Delay End" in ask("LG FV1408G4W chặn mấy phím cho bé")["text"]
    assert "Delay End" in ask("Dry với Rinse+ phải không")["text"]
    answer = ask("vậy tắt tiếng bíp luôn đi")
    assert "Rinse+" in answer["text"] and "Dry" in answer["text"]
    assert "Delay End" not in answer["text"]


def test_khong_nhac_lai_viec_da_kiem_tra(ask):
    assert "vòi nước khác" in ask("FV1410S4P báo IE")["text"]
    assert "2. " in ask("vòi khác ở bếp vẫn ra mạnh")["text"]
    assert "ống xả" in ask("nhìn kỹ thì ra OE")["text"]
    assert ask("ống ngoài thẳng rồi, vẫn y vậy")["status"] == "handoff"


def test_xem_nguon_khac_voi_tat_nguon(ask):
    assert "Hơi nước" in ask("EWF9023P5WC mở khóa phím")["text"]
    assert "vẫn giữ khóa" in ask("nếu tắt nguồn có hết khóa không?")["text"]
    response = ask("xem nguồn")
    assert "trang 20" in response["text"] and "EWF9023P5WC" in response["text"]
    assert ask("SS WW10TP44DSH/SV LC1")["can_follow"]
    assert "WW10TP44DSH" in ask("cho mình xem chỗ sách ghi")["text"]


def test_phai_ro_dong_truoc_khi_go_loc(ask):
    a = ask("bấm nút nào cũng ghi LoC, máy Electrolux")
    assert a["status"] == "ask_model" and "Nhiệt Độ" not in a["text"]
    assert "Nhiệt Độ" in ask("tem máy ghi EWF1025DQWB")["text"]
    assert "unL" in ask("bao giờ được buông tay ra?")["text"]


def test_hoi_them_do_va_doi_model(ask):
    r = ask("WW90TP44DSB/SV giặt rồi muốn mở cái cửa con để nhét thêm khăn")
    assert "cửa chính" in r["text"] and "AddWash" not in r["text"]
    r = ask("xem lại tem rồi đúng là WW90TP54DSB/SV, thêm được chưa?")
    assert "AddWash" in r["text"] and "nóng" in r["text"]
    r = ask("nước vẫn còn nóng 60 độ đó")
    assert "khóa" in r["text"] and "50" in r["text"]


def test_giu_y_khi_doi_may_khong_ho_tro(ask):
    assert not ask("máy lạnh LG có làm mát nhanh được không")["refs"]
    assert not ask("cái này LG thật chứ không phải Daikin")["refs"]
    r = ask("vậy máy lạnh Daikin FTKB35ZVMV của phòng bên thì sao")
    assert "POWERFUL" in r["text"] and r["model"] == "FTKB35ZVMV"


def test_tinh_trang_va_huong_dan_co_cung_ma(ask):
    assert "Giặt nhanh" in ask("T2511VBTB đồ bẩn nhẹ")["text"]
    assert "tự xả" in ask("WA12T5360BY/SV mở nắp làm máy tự xả và hiện CL")["text"]
    assert "Thời gian giặt" in ask("hết CL rồi bấm gì")["text"]
    assert ask("CL và 9C4")["danger"]


def test_uu_tien_xu_ly_ro_khi(ask):
    ask("máy lạnh có mùi gas")
    r = ask("tắt máy qua remote được chứ?")
    assert r["danger"] and "điều khiển" in r["text"] and not r["can_follow"]


def test_khong_tao_dieu_kien_mo_khi_da_cay(ask):
    ask("EWF9025DQWB vẫn khóa cửa")
    assert ask("đã cạy cửa bằng tua vít rồi")["danger"]
    assert ask("xả nước không vắt được không?")["danger"]


def test_hoi_gio_ket_thuc_can_neu_thoi_luong_thuc_te(ask):
    a = ask("WW80T3020WW/SV tối 8h muốn đồ xong đúng 11h, phải hẹn mấy tiếng")
    assert "3 giờ" in a["text"] and "11" in a["text"]
    b = ask("máy EWF1023P5SC muốn hẹn giặt xong sau 6 tiếng")
    assert "6 giờ" in b["text"] and b["refs"]
    c = ask("hẹn giặt xong sau 33 tiếng được không")
    assert "24 giờ" in c["text"] and "đặt 33" not in c["text"].lower()


def test_cam_ket_dung_phim_khi_chua_ro_model(ask):
    a = ask("LG báo CL, không bấm được")
    assert (
        "model" in a["text"].lower()
        and "Bật nguồn" not in a["text"]
        and not a["can_follow"]
    )
    b = ask("tem ghi FV1408G4W")
    assert "Delay End" in b["text"] and "Chương trình" not in b["text"]


def test_phan_biet_den_chop_voi_lenh_do_ma(ask):
    r = ask("máy lạnh Pana dừng, đèn cam TIMER chớp chớp")
    assert r["status"] == "ask_model" and "CHECK" not in r["text"]
    assert "SELECT" in ask("CS-U12BKH-8")["text"]


def test_dinh_chinh_minh_hoa_khong_lay_lam_ma_loi(ask):
    a = ask("máy Samsung WW90TP54DSH có thông báo cấp nước")
    b = ask("4C là ví dụ thôi, máy ko báo 4C đâu")
    assert "không báo 4C" in b["text"] and "tra" not in b["text"].lower()
    c = ask("chỉ hiện kiểm tra nguồn cấp nước")
    assert c["refs"] == a["refs"] and "vòi" in c["text"]


def test_huy_chong_moc_tu_dong_khac_dung_mot_lan(ask):
    a = ask("Daikin FTKB25ZVMV không muốn tự chạy chống mốc nữa")
    assert "MOLD" in a["text"] and "2 giây" in a["text"] and "để cài" not in a["text"]
    b = ask("máy đang chạy chống mốc, dừng ngay bây giờ")
    assert "ON/OFF" in b["text"] and "hai lần" in b["text"]
    assert b["refs"] != a["refs"]


def test_dung_ma_phan_biet_nhan_dang_dong(ask):
    r = ask("Máy lạnh mẫu U9 cứ mở sớm hơn tôi cài")
    assert "mã U9" not in r["text"] and "model" in r["text"].lower()
    r = ask("đúng là Panasonic CS-U9BKH-8")
    assert "15 phút" in r["text"]


def test_goi_y_thuoc_dung_may(ask):
    a = ask("Máy giặt LG cửa ngang")
    assert "cửa trước" in a["text"] and not a["refs"]
    assert a["suggestions"]
    b = ask(a["suggestions"][0])
    assert b["refs"] and "T251" not in b["text"]


def test_hoi_an_toan_khi_dang_vat(ask):
    a = ask("LG T2511VBTB đang giặt có khói ở ổ điện")
    assert a["danger"]
    b = ask("tắt bằng điều khiển là đủ chưa?")
    assert b["danger"] and not b["can_follow"] and "điều khiển" in b["text"]
