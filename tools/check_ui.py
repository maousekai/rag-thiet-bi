"""Kiểm tra ứng dụng đang chạy cục bộ bằng hai phiên Gradio độc lập."""

import argparse
from pathlib import Path

from gradio_client import Client, handle_file


def check(port):
    url = f"http://127.0.0.1:{port}/"
    a = Client(url, verbose=False)
    b = Client(url, verbose=False)
    names = set(a.view_api(print_info=False, return_format="dict")["named_endpoints"])
    assert names == {
        "/lookup",
        "/read_panel",
        "/confirm_panel",
        "/next_step",
        "/pages",
    }, names

    def ask(client, text):
        return client.predict(text, None, None, api_name="/lookup")

    r = ask(a, "Máy giặt Samsung 4C")
    assert "#page=47" in r and "vòi cấp nước" in r and r.count('class="step"') == 1
    r = ask(b, "LG LE")
    assert (
        "Ngắt điện và gọi thợ" in r
        and "báo cho kỹ thuật viên" in r
        and "30 phút" not in r
    )
    r = a.predict("Samsung 4C", None, "", "", api_name="/next_step")
    assert r.count('class="step"') == 2 and "Samsung" in r and "LE · " not in r
    r = a.predict("ổ cắm bốc khói", None, "", "", api_name="/next_step")
    assert "Dừng ngay" in r and "114" in r and "115" in r and 'class="step"' not in r
    assert "Cần thêm hãng" in ask(b, "4C")
    assert "Chưa có nguồn phù hợp" in ask(b, "LG ZZ9")
    assert "#page=18" in ask(b, "Panasonic đèn TIMER nhấp nháy")
    assert "#page=25" in b.predict("LG khóa trẻ em", None, None, api_name="/pages")
    print(
        "Đạt kiểm tra tra cứu, nguồn, chuyển bước, cảnh báo và tách phiên.", flush=True
    )
    f = Path(__file__).resolve().parents[1] / "examples/panel.png"
    raw = a.predict(handle_file(str(f)), None, "", api_name="/read_panel")
    assert tuple(raw[:3]) == ("LG", "T2512VBTB", "DE"), raw[:4]
    assert "Chờ xác nhận" in raw[-1] and "trang 31" not in raw[-1]
    r = b.predict("LG", "T2512VBTB", "DE", "", api_name="/confirm_panel")
    assert "Hãy đọc ảnh" in r
    r = a.predict("LG", "T2512VBTB", "DE", "", api_name="/confirm_panel")
    assert "#page=31" in r and "Đóng cửa" in r
    print("Đạt kiểm tra nhận dạng ảnh mẫu, xác nhận và bảo vệ trạng thái ảnh.")
    if "Mô hình tạm ngừng" in r:
        raise RuntimeError("Đã dùng dự phòng, cần kiểm tra mô hình.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=7860)
    check(p.parse_args().port)
