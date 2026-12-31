# Tiến độ · 29/12/2026

## Sử dụng

Tải [NhaMinh-v2.1.exe](https://github.com/maousekai/rag-thiet-bi/releases/download/v2.1.0/NhaMinh-v2.1.exe) từ [Releases](https://github.com/maousekai/rag-thiet-bi/releases/tag/v2.1.0). Mở ứng dụng, chọn **Link khách** rồi **Chạy đầy đủ**. Máy mới khởi đầu ở **Chỉ máy này**. Chọn [hướng dẫn điện thoại](docs/online.md) để xem cách quét, đổi mã và dừng truy cập. Máy Windows mới cần [thiết lập](docs/windows.md) trước khi chạy LM Studio.

- Web chat hỗ trợ sáng tối, chỉnh hiệu ứng, ba mức xử lý, xác nhận ảnh, nguồn thu gọn và lịch sử tùy chọn. Kết quả nhanh có thời gian chờ hiển thị mặc định 2,3 giây. Cảnh báo nguy hiểm bỏ qua thời gian chờ thêm.
- Ứng dụng hỗ trợ 29 sách, 5 hãng, 93 model, 153 cặp hãng và mã, 597 dòng mã theo ấn bản và 469 mục hướng dẫn. [Thư viện bổ sung](docs/tai-lieu-mo-rong.md) tách khỏi bộ 10 sách gốc. Xem [phạm vi và giả định](ASSUMPTIONS.md).
- [Công việc phát hành](.scratch/phat-hanh/02-ung-dung-windows.md) dùng một EXE cho LM Studio, OCR, Qwen trực tiếp và Ollama. Các tệp dòng lệnh nằm trong `tools/cli`. EXE chưa ký số. Bản chứa trọng số trên Releases có SHA-256 tại [hướng dẫn Windows](docs/windows.md#kiểm-tra-sha-256). Bản gọn trong Git dùng [desktop/checksums.json](desktop/checksums.json).
- Bản LM Studio dùng Qwen3-VL-4B Q4 và BGE-M3 Q8, chạy trên máy Windows. Mô hình trực tiếp có thể dùng GGUF. Kiểm thử Ollama thật ở máy phát triển là `NOT_RUN` vì chưa có máy chủ Ollama. Giao tiếp Ollama đã thử với máy chủ mô phỏng.

## Bản 2.1 ngày 29/12/2026

- [Một ảnh và tên thiết bị](docs/anh-v21.md) hỗ trợ chọn loại máy không bắt buộc biết hãng hoặc mã trên tem. Mở **+ → Tìm ảnh và hướng dẫn** để tra trong 463 mã. 407 mã có đường dẫn ảnh, 261 mã có PDF đã mở, 44 mã chỉ có đường dẫn hướng dẫn. Trong 161 tệp khác nhau có 18 tệp trùng với thư viện trước. Giữ nguyên 29 sách dùng để trả lời từng bước.
- 486 ảnh huấn luyện gồm 306 ảnh bổ sung có giấy phép. 60/75 ảnh kiểm tra độc lập đúng nhóm so với 58/75 ở v2.0. Bốn ảnh gợi ký hiệu, cả 75 lượt đều chờ đối chiếu. Ảnh cửa hàng nền trơn còn khó nhận. Chi tiết và giới hạn ở [báo cáo](docs/anh-v21.md).
- Đã thử 515 ca tự động, đối chiếu bằng chứng đã khóa, kiểm 10.181 truy vấn theo thư viện và 143 lượt hội thoại. Đúng 99/100 trang, dừng đủ 23/23 lượt. DC27.3 tiếp tục giữ cảnh báo từ lượt trước.
- Đã chạy EXE 2.1 có bộ nhận ảnh trong thư mục riêng, kiểm tra ba tệp giải nén, nhập mã máy mới, nhận ảnh máy giặt và dừng bằng chế độ kiểm thử. Đã thử web qua LM Studio, phiên khách mô phỏng và thu hồi. Kiểm tra trực quan trên Edge và thử lại 4G với điện thoại thật cho 2.1 là `NOT_RUN` do điều khiển trình duyệt đã dừng và chưa có lần quét mới.

## Kiểm chứng v2.0

- [Ảnh và hội thoại](docs/anh-v2.md) · Đúng loại 17/17 ảnh toàn cảnh có cả đối chứng. Đọc trọn 14/20 mã thật và gợi nhầm 1/4 ảnh âm tính. Tất cả 44 ảnh đều dừng ở bước xác nhận hoặc yêu cầu bổ sung. Xem giới hạn và dữ liệu phát triển trong báo cáo.
- Hội thoại · Đúng 99/100 trang và chặn 23/23 lượt cần dừng trong 143 lượt thử. Kiểm tra theo danh mục đạt 10.181/10.181. Giữ nguyên bản khóa và đối soát bằng chứng thành công.
- Windows · 500/500 ca tự động, có cả thao tác khoanh ảnh và hủy vùng chọn mô phỏng trên màn hình cảm ứng. Mở bản EXE chứa bộ nhận ảnh ở thư mục riêng, kiểm tra mã băm sau giải nén, thử OCR, xác nhận mã LG DE, nhận diện máy giặt cửa trước và tắt web thành công. Kiểm tra trên Edge với LM Studio, BGE-M3, ảnh mẫu, theo dõi bước vừa thử và khung 390 × 844. Gửi ảnh thật qua giao diện máy chủ. Thử chọn tệp tự động trong Edge bị chặn do tiện ích không có quyền đọc tệp. Không đổi quyền trình duyệt.
- Đường khách thử trong máy với tên miền mô phỏng và web thật. Gửi 4C, chuyển bước, nhận máy cửa trên, chặn yêu cầu sau ngắt. Kiểm tra v2 qua 4G trên máy thật là `NOT_RUN`. Lần xác nhận trực tiếp bên dưới thuộc bản trước.

## Kiểm chứng bản trước ngày 28/12/2026

- Bộ chuẩn đạt 10/10. Bộ tự động trên Windows đạt 357/357, gồm kiểm tra cửa sổ WPF bằng QR giả, kiểm tra trình duyệt điện thoại mô phỏng và các trường hợp cảnh báo, xác nhận, mức tự xử lý.
- Bản độc lập ở thư mục riêng đã khởi động và dừng máy chủ OCR ở cổng 7860. Cổng 7861 chạy LM Studio. Samsung 4C trả trang 47, ảnh mẫu LG DE cần xác nhận rồi trả trang 31. Kiểm thử web có chuyển bước, báo khẩn và tách hai phiên.
- [Link khách](.scratch/phat-hanh/03-quet-ma-dien-thoai.md) đã kiểm tra bằng cách đọc địa chỉ từ ảnh QR, gửi câu hỏi và ảnh qua Internet với hai kiểu nhận dạng trình duyệt iPhone và Android. Trên Edge ở 375 px, qua **Continue** của Microsoft rồi nhận đúng trang 47 mà không cần đăng nhập. Đã kiểm tra bố cục 360 × 432 khi diện tích nhập liệu bị thu hẹp. Các phép đo này chạy trên máy tính.
- **Thử trên điện thoại thật ngày 28/12**. Chủ máy xác nhận đã mở bằng QR khách và chat được. Không ghi nhận loại mạng, hệ điều hành hay số liệu độ trễ trên điện thoại. Kết quả này tách riêng với 357 ca kiểm thử tự động.
- [Ảnh Internet](docs/anh-thuc-te.md) có 22 mẫu, mỗi lần chạy 66 lượt. Sau sửa, Cân bằng đúng 11/18 mã, yêu cầu chụp lại 4/4 ảnh không mã. Riêng nhóm bảng điều khiển đúng 6/12. Giữ bước xác nhận của người dùng.

## Kết quả thí nghiệm

[Đánh giá chính thức](.scratch/phat-hanh/01-danh-gia.md) đã hoàn tất trên Kaggle riêng tư với Qwen3-VL-4B-Instruct FP16 và BGE-M3. Có 120 lượt dev, 280 lượt test và 40 ảnh tổng hợp. Đã đối soát đủ 14 tệp. Cấu hình D đạt 6/6 ngưỡng với 49/49 câu có đáp án, 21/21 câu cần hỏi lại hoặc từ chối, 21/21 cảnh báo và 39/40 mã ảnh. Ảnh 15 nhầm `EF0` thành `EFO`. Tinh chỉnh là `NOT_RUN` vì phép đo dev đạt ngưỡng ngay từ đầu.

[Bảng đối chiếu](results/dashboard.html) · [Báo cáo](results/report.md) · [Cách kiểm chứng và giới hạn](docs/danh-gia.md) · [Sổ sự cố](ERRORS.md) · [Bàn giao](AGENTS.md)

Khi cập nhật giao diện, giữ nguyên dữ liệu và lõi chấm đã khóa. Chỉ đối soát bằng `python -m tools.import_evidence`. Nếu mở rộng ảnh thật, cần xin phép chủ ảnh và dành riêng tập mới để đo, tránh dùng lại ảnh đã xem để kết luận hiệu quả chung.
