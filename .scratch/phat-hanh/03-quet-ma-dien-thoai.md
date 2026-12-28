# Quét mã để mở chat trên điện thoại

- Status · ready-for-agent
- Kết quả · Đã qua kiểm tra phần mềm. Người dùng xác nhận vào và chat được trên điện thoại thật.
- Owner · Codex, phối hợp với nhóm rà soát giao diện
- Tệp phụ trách · desktop/, tools/desktop.py, tools/share.py, tools/guest.py, src/web/, tests/test_guest.py, tests/test_guest_ui.py, tests/test_phone_ui.py, docs/online.md.
- Mục tiêu · Mở phiên khách từ điện thoại có Internet mà không cần cài đặt hay đăng nhập. Dừng chia sẻ ngay trong ứng dụng.
- Nghiệm thu · Đọc lại được URL đầy đủ từ ảnh QR thực tế, thử hỏi và xác nhận ảnh qua đường dẫn HTTPS, tách lịch sử của từng người dùng, kiểm tra dừng và chạy lại. Không công bố cổng mô hình, Gradio hay quyền điều khiển máy.

## Comments

Đã tái hiện trang trống khi đường dẫn có thêm tham số, mô phỏng ảnh QR bị mờ và kiểm tra khả năng gửi tin trên trình duyệt nhúng. Khi Cloudflare trả 530, ứng dụng thử đường khách tạm qua Microsoft. Đã kiểm tra chuyển tiếp trong Edge 375 px và bố cục 360 × 432. Nhấn Continue, không đăng nhập, gửi Samsung 4C được nguồn trang 47. Hai phiên HTTP có chuỗi nhận dạng iPhone và Android đều gửi được tin và ảnh LG DE rồi xác nhận ở trang 31.

Đã thêm phép thử tích hợp `--verify --layout` ngoại tuyến với QR giả. Đọc lại từ ảnh WPF ở lần đầu hiển thị và kích thước nhỏ, xác minh mã biến mất khi ngắt. Bản cũ trượt ngay khung đầu, bản mới qua đủ ba khung. Xem [hướng dẫn truy cập](../../docs/online.md) và [thời gian lưu ngữ cảnh](../../README.md#lịch-sử-và-dữ-liệu).
