# Kiểm chứng bản phát hành

- Status · ready-for-agent
- Kết quả · Đã hoàn tất và xác minh.
- Owner · Codex
- Tệp phụ trách · src/, tools/, tests/, results/, tài liệu gốc.
- Mục tiêu · Hoàn thiện ứng dụng, đo trên bản khóa, nộp gói không có khóa truy cập hoặc PDF gốc.
- Tiêu chí nghiệm thu · Kiểm thử chuẩn đạt, có nguồn theo trang, các kết quả chưa đo có lý do, chỉ chạy test một lần, gói sạch hoạt động.

## Comments

Đã hoàn thành web, thử nghiệm LM Studio và Dev Tunnels riêng tư, đạt 10 ca chuẩn. Đã khóa lõi đánh giá. Kaggle v1 dừng trước dev. Lượt v2 hoàn thành trên Qwen3-VL-4B-Instruct FP16 và BGE-M3. D đạt Hit@3 ở 6/6 câu triệu chứng dev nên không tinh chỉnh.

Đã đối chiếu gói gốc với nhật ký và bản lưu. Đã chạy `python -m tools.validate_results results/dev`, `python -m tools.validate_results results` và `python -m tools.import_evidence`. Cả ba bước đều xác nhận kết quả khớp. Đủ 14 tệp công bố, 120 lượt dev, 280 lượt test và 40 ảnh tổng hợp. Không chấm lại test.

D đạt 6/6 ngưỡng. Đúng 49/49 câu có nguồn, hỏi lại hoặc từ chối đúng 21/21 câu, cảnh báo ở 21/21 câu nguy hiểm. Bộ đọc ảnh đúng 39/40 mã. Ảnh số 15 có mã `EF0` được đọc thành `EFO`. Giữ nguyên lỗi này trong [báo cáo](../../results/report.md) và [bảng đối chiếu](../../results/dashboard.html).

Xem [cách kiểm chứng và giới hạn](../../docs/danh-gia.md). Kết quả ứng dụng Windows và [ảnh công khai](../../docs/anh-thuc-te.md) được ghi riêng.
