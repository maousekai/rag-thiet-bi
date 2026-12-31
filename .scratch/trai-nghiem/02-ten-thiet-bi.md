# Tên thiết bị từ một ảnh

- Status · ready-for-agent
- Owner · Codex phụ trách nhận dạng, chat và đóng gói. Ba nhóm ảnh phụ trách máy giặt, điều hòa và bộ kiểm tra độc lập.
- Tệp phụ trách · src/eyes.py, src/scene.py, src/chat.py, src/web/, src/app.py, tools/, tests/, docs/.
- Mục tiêu · Khi chưa biết mã máy, người dùng có thể gửi một ảnh hoặc chọn tên loại thiết bị và hỏi tiếp.
- Nghiệm thu · Thử qua Chat.turn, web trên Edge, phiên khách và EXE. Xác nhận loại máy trước, không đoán mã máy. Kiểm tra giữ cảnh báo và bước xác nhận ký hiệu. So cùng ảnh mới giữa bản cũ và bản mới sau khi chốt. Không đưa ảnh gốc hoặc trọng số vào Git.

## Comments

29/12/2026 · Đã triển khai chọn tên thiết bị, đọc tem và tra ảnh hoặc tài liệu theo mã. Các nhóm đã hoàn tất chỉ mục Điện Máy Xanh, trang hãng tại Việt Nam và các cửa hàng nước ngoài. Xem [bàn giao](../../docs/anh-v21.md) và [kiểm chứng](../../PROGRESS.md). Giữ nguyên bộ chấm đã khóa.

Còn có thể cải thiện nhận điều hòa ở góc xa, phân biệt máy sấy, nhận ảnh sản phẩm trên nền trắng và tránh gợi mã ở ảnh toàn cảnh. Cần tập kiểm tra khác cho vòng sau. Không sử dụng 75 ảnh đã chấm để chỉnh ngưỡng. Chưa kiểm tra trực quan lại trong Edge hoặc quét QR 2.1 trên điện thoại thật.
