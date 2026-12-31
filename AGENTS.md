# Làm việc trong dự án

Đọc PROGRESS.md và ASSUMPTIONS.md trước khi sửa. Tra ERRORS.md nếu lỗi lặp lại. Viết giải thích và chú thích bằng tiếng Việt.

- Khi sửa dữ liệu, đối chiếu ảnh trang PDF với văn bản. Giữ số trang tính từ 1 trong tệp và mã băm bản nguồn. Mỗi model chỉ dùng được với sách đã kiểm chứng.
- Khi sửa câu trả lời, đọc docs/adr/0001-an-toan.md. Tạo ca kiểm thử tái hiện rồi chạy python -m pytest -q. Kiểm tra qua giao diện công khai của hệ thống.
- Khi sửa truy xuất, chỉ dùng tập dev. Giữ nguyên đề, ngưỡng và tập test sau khi khóa. Báo kết quả chưa đo bằng NOT_RUN và lý do.
- Chỉ đưa mã nguồn, dữ liệu đã xử lý và ảnh tổng hợp vào bộ chạy Kaggle riêng tư. Giữ tài khoản, khóa, ảnh người dùng, PDF và trọng số ngoài Git và gói nộp.
- Chỉ đọc bằng GitHub connector. Nếu người dùng yêu cầu ghi GitHub, dùng xác thực cá nhân, giữ nguyên danh tính Git. Hỏi trước khi dùng ứng dụng có huy hiệu.

## Bản phát hành

- Chạy `python -m tools.package --tracked` để so danh mục với Git. Chỉ đưa dữ liệu đã xử lý, ảnh tổng hợp và kết quả theo danh mục vào gói.
- Kiểm tra trước bằng `python -m pytest -q`. Nếu có trọn bộ kết quả, dùng `python -m tools.import_evidence` để so cả báo cáo. Không chấm lại test.
- Khi sửa giao diện chat, khởi động ở cổng thử, dùng `python -m tools.check_web --port 7864` với cổng tương ứng và kiểm tra trên Edge cả máy tính lẫn màn hình hẹp. Không tự đổi quyền mạng hoặc mở một dịch vụ công khai.

## Ứng dụng và phiên khách

- Đọc [hướng dẫn Windows](docs/windows.md) và [hướng dẫn điện thoại](docs/online.md). Chỉ mở link khi chủ máy chọn chia sẻ. Mặc định trên máy mới là cục bộ.
- Chỉ đường dẫn có mã mời mới được vào chat khách. Giữ cổng Gradio, máy chủ mô hình, tệp máy chủ và lệnh điều khiển trong máy. Không đổi quyền đường Microsoft riêng tư. Không ghi QR, link, cookie hoặc ảnh thật vào kho mã, nhật ký và kết quả công bố.
- Sau khi sửa tệp đóng gói hoặc giao diện Windows, dựng lại bằng `python -m tools.build_windows` trước khi chạy bộ kiểm thử. Kiểm tra cả tệp `NhaMinh.exe` lẫn `desktop/checksums.json`. Đừng làm gián đoạn phiên có người dùng.
- Kiểm tra bằng `python -m pytest -q tests/test_desktop.py tests/test_guest.py tests/test_guest_ui.py tests/test_phone_ui.py tests/test_timing.py`. Bài thử Windows dùng QR giả, đọc ảnh render của cửa sổ. Ghi rõ đâu là thử mô phỏng và đâu là quét trực tiếp bằng điện thoại.
- Khi kết quả đã khóa, dùng `python -m tools.import_evidence` để đối soát. Không huấn luyện hoặc sửa đáp án theo test. Ghi riêng thử nghiệm ảnh Internet và giới hạn của bản Windows.

## Ảnh và hội thoại v2

- Đọc [phép đo và giới hạn](docs/anh-v2.md) trước khi sửa nhận ảnh. Giữ 44 ảnh đã đo ngoài tập phát triển. Dùng ảnh mới có quyền sử dụng để đánh giá lần sau. Đừng đưa ảnh khách vào huấn luyện.
- Thư viện của bản chat nằm ở `src/library`. Khi đổi nội dung hướng dẫn, kiểm tra lại chỉ mục bằng `tools.guide_vectors`, chạy `python -m tools.check_catalog --all-queries` và `python -m tools.check_dialogue`. Kiểm tra câu hỏi nối tiếp qua web.
- Bản Git và gói nộp chỉ chứa EXE gọn. Bản Releases chứa bộ nhận ảnh có mã băm riêng. Khi phát hành theo yêu cầu, kiểm tra thành phần, quyền truy cập kho, SHA-256 sau tải lại và chế độ mặc định trên máy trống. Không đưa thư mục làm việc vào bộ cài.

## Cập nhật tên thiết bị và ảnh 2.1

Đọc [báo cáo và quy trình cập nhật](docs/anh-v21.md). Bảng sản phẩm dùng để tìm tên, ảnh và URL. Chỉ dùng thư viện đã kiểm chứng để đưa quy trình xử lý. Tách đúng hậu tố quốc gia, các tài liệu dùng chung cả dòng và PDF chưa tải. Giữ 75 ảnh thử, ảnh cửa hàng và ảnh người dùng ngoài huấn luyện. Khi thêm nguồn, ghi công từng ảnh, chạy `python -m tools.prepare_devices` và `python -m tools.update_products`. Thử trường hợp người dùng sửa mã trên tem sau khi nêu mã lỗi.

## Agent skills

### Issue tracker

Ghi từng việc trong Markdown cục bộ theo docs/agents/issue-tracker.md.

### Triage labels

Phân loại việc theo năm trạng thái ở docs/agents/triage-labels.md.

### Domain docs

Dùng chung một bảng thuật ngữ và sổ quyết định, xem docs/agents/domain.md.
