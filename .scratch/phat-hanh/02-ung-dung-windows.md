# Một ứng dụng Windows cho toàn bộ cách chạy

- Status · ready-for-agent
- Kết quả · Đã hoàn tất và xác minh.
- Owner · Codex
- Tệp phụ trách · desktop/, tools/desktop.py, tools/build_windows.py, tests/test_desktop.py, README.md, docs/online.md.
- Mục tiêu · Mở một tệp NhaMinh.exe để chọn cách chạy và dừng ngay trong cửa sổ. Ưu tiên LM Studio, BGE-M3 và kết nối riêng trên máy đã cấu hình.
- Tiêu chí nghiệm thu · Đóng được web và đường dẫn do ứng dụng bật, không tắt chương trình khác, không cần cửa sổ dòng lệnh, có thể lấy tệp riêng khỏi thư mục mã nguồn, kiểm tra khởi động lại và dữ liệu tra cứu trên Edge.

## Comments

Đã kiểm tra tệp độc lập từ thư mục riêng với `--verify`. Phiên OCR tự chuẩn bị 107 gói, mở web 7860, qua kiểm thử ảnh và nguồn, nhận lệnh dừng rồi giải phóng cổng. Phiên đầy đủ với LM Studio trên máy dùng cổng 7861. Giữ nguyên phần mềm đã chạy từ trước. Đã xử lý trường hợp phiên cũ vừa dừng còn để Qwen với tên tạm.

Giữ nguyên lõi thí nghiệm, không đóng gói trọng số, khóa truy cập hay đường dẫn riêng. Khi chuyển sang máy mới, dùng Python nhúng có chữ ký gốc và các gói đã ghim.
