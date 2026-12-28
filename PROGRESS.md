# Tiến độ · 28/12/2026

## Sử dụng

Mở [NhaMinh.exe](NhaMinh.exe), chọn **Link khách** rồi **Chạy đầy đủ**. Máy mới khởi đầu ở **Chỉ máy này**. Chọn [hướng dẫn điện thoại](docs/online.md) để xem cách quét, đổi mã và dừng truy cập. Máy Windows mới cần [thiết lập](docs/windows.md) trước khi chạy LM Studio.

- Web chat hỗ trợ sáng tối, chỉnh hiệu ứng, ba mức xử lý, xác nhận ảnh, nguồn thu gọn và lịch sử tùy chọn. Kết quả nhanh có thời gian chờ hiển thị mặc định 2,3 giây. Cảnh báo nguy hiểm bỏ qua thời gian chờ thêm.
- Dữ liệu đã đối chiếu theo 10 ấn bản, 5 hãng, 36 model, 131 mã hoặc trạng thái, 152 bản ghi theo ấn bản, 29 thẻ triệu chứng và 278 đoạn văn. Xem [phạm vi và giả định](ASSUMPTIONS.md).
- [Công việc phát hành](.scratch/phat-hanh/02-ung-dung-windows.md) dùng một EXE cho LM Studio, OCR, Qwen trực tiếp và Ollama. Các tệp dòng lệnh nằm trong `tools/cli`. EXE chưa ký số. Có SHA-256 và bản kê thành phần ở [desktop/checksums.json](desktop/checksums.json).
- Bản LM Studio dùng Qwen3-VL-4B Q4 và BGE-M3 Q8, chạy trên máy Windows. Mô hình trực tiếp có thể dùng GGUF. Kiểm thử Ollama thật ở máy phát triển là `NOT_RUN` vì chưa có máy chủ Ollama. Giao tiếp Ollama đã thử với máy chủ mô phỏng.

## Kiểm chứng

- Bộ chuẩn đạt 10/10. Bộ tự động trên Windows đạt 357/357, gồm kiểm tra cửa sổ WPF bằng QR giả, kiểm tra trình duyệt điện thoại mô phỏng và các trường hợp cảnh báo, xác nhận, mức tự xử lý.
- Bản độc lập ở thư mục riêng đã khởi động và dừng máy chủ OCR ở cổng 7860. Cổng 7861 chạy LM Studio. Samsung 4C trả trang 47, ảnh mẫu LG DE cần xác nhận rồi trả trang 31. Kiểm thử web có chuyển bước, báo khẩn và tách hai phiên.
- [Link khách](.scratch/phat-hanh/03-quet-ma-dien-thoai.md) đã kiểm tra bằng cách đọc địa chỉ từ ảnh QR, gửi câu hỏi và ảnh qua Internet với hai kiểu nhận dạng trình duyệt iPhone và Android. Trên Edge ở 375 px, qua **Continue** của Microsoft rồi nhận đúng trang 47 mà không cần đăng nhập. Đã kiểm tra bố cục 360 × 432 khi diện tích nhập liệu bị thu hẹp. Các phép đo này chạy trên máy tính.
- **Thử trên điện thoại thật ngày 28/12**. Chủ máy xác nhận đã mở bằng QR khách và chat được. Không ghi nhận loại mạng, hệ điều hành hay số liệu độ trễ trên điện thoại. Kết quả này tách riêng với 357 ca kiểm thử tự động.
- [Ảnh Internet](docs/anh-thuc-te.md) có 22 mẫu, mỗi lần chạy 66 lượt. Sau sửa, Cân bằng đúng 11/18 mã, yêu cầu chụp lại 4/4 ảnh không mã. Riêng nhóm bảng điều khiển đúng 6/12. Giữ bước xác nhận của người dùng.

## Kết quả thí nghiệm

[Đánh giá chính thức](.scratch/phat-hanh/01-danh-gia.md) đã hoàn tất trên Kaggle riêng tư với Qwen3-VL-4B-Instruct FP16 và BGE-M3. Có 120 lượt dev, 280 lượt test và 40 ảnh tổng hợp. Đã đối soát đủ 14 tệp. Cấu hình D đạt 6/6 ngưỡng với 49/49 câu có đáp án, 21/21 câu cần hỏi lại hoặc từ chối, 21/21 cảnh báo và 39/40 mã ảnh. Ảnh 15 nhầm `EF0` thành `EFO`. Tinh chỉnh là `NOT_RUN` vì phép đo dev đạt ngưỡng ngay từ đầu.

[Bảng đối chiếu](results/dashboard.html) · [Báo cáo](results/report.md) · [Cách kiểm chứng và giới hạn](docs/danh-gia.md) · [Sổ sự cố](ERRORS.md) · [Bàn giao](AGENTS.md)

Khi cập nhật giao diện, giữ nguyên dữ liệu và lõi chấm đã khóa. Chỉ đối soát bằng `python -m tools.import_evidence`. Nếu mở rộng ảnh thật, cần xin phép chủ ảnh và dành riêng tập mới để đo, tránh dùng lại ảnh đã xem để kết luận hiệu quả chung.
