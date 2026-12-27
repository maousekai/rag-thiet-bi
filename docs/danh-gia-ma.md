# Rà soát mã trước phát hành

Bản đối chiếu là `77dc1e4`. Hai lượt đọc độc lập so với quy ước dự án và yêu cầu trong kế hoạch. Các nhận xét bên dưới mô tả trạng thái trước sửa. Phần sau dấu mũi tên ghi cách xử lý. Số dòng chỉ áp dụng cho bản đã rà soát.

## Standards

Năm điểm trái với [quyết định an toàn](adr/0001-an-toan.md) và [quy ước dự án](../AGENTS.md).

1. `src/chat.py` 180, 200 và `src/web/chat.js` 535, 642. Đang xem Samsung 4C, gõ LG LE rồi nhấn Chưa hết có thể làm mất cảnh báo. → Kiểm tra nội dung nháp trước thao tác và giữ nó trong tin nhắn. Đổi thiết bị thì yêu cầu tra lại.
2. `src/retrieve.py` 36. Một số cách nói rò khí và rò ga không được ưu tiên. → Kiểm tra thêm ở `Interaction.warning` trước xử lý ảnh, hướng dẫn và tra cứu. Giữ nguyên mã đã khóa.
3. `src/chat.py` 228–234. Ảnh E10 không có model làm mất EWF1141R9SB đã ghim và có thể trả trang của EWF7525DGWA. → Giữ model đã ghim, kiểm tra xung đột trước xác nhận và trước ghép nguồn.
4. `src/interaction.py` 38–41. Có thể hướng dẫn dùng điều khiển điều hòa cho máy giặt Panasonic. → Xét loại máy và tập ấn bản phù hợp ở cả nút đèn nháy và lời nhắn.
5. `src/interaction.py` 66–68. Ảnh bị nhận thành đèn nháy có thể đưa bước CHECK sớm. → Hỏi xác nhận nháy và hãng trước khi đưa hướng dẫn trên điều khiển.

Bốn rủi ro bổ sung được ghi nhận riêng.

- `tools/stage.py` chọn ảnh qua mẫu tên và để sót tệp đích. → Chỉ dùng 40 tên được ghi là tổng hợp, loại liên kết tệp và từ chối thư mục có tệp ngoài danh sách.
- `src/web/chat.js` có thể ghi trở lại lịch sử đã xóa từ thẻ khác. → Theo dõi biến động lưu trữ, bỏ lượt về muộn của cuộc trò chuyện đã bị xóa. Thử bằng hai thẻ Edge và tải lại trang.
- `tools/online.py` có thể lưu định danh trước khi tạo cổng thành công. → Kiểm tra chủ đích, quyền và số phiên trước khi phục hồi cổng còn thiếu. Chế độ kiểm tra chỉ đọc.
- `src/view.py` sao chép bảng tên mô hình thiếu hai lựa chọn. → Dùng chung `src.providers.NAMES`. Đã có kiểm thử LM Studio và Ollama.

## Spec

1. Kế hoạch dòng 99 yêu cầu bỏ qua mọi bước tra cứu khi khẩn cấp. Sau khi báo khói, câu hỏi tiếp theo về LG CL có thể trả bước bật nguồn. Nội dung nháp mới khi bấm nút bước tiếp cũng gặp tình trạng tương tự. → Duy trì cảnh báo trong cuộc trò chuyện, cung cấp nút mở máy khác và kiểm tra lại trước khi gọi AI.
2. Cũng ở dòng 99, “LG CL, tôi sờ vỏ máy bị giật” chưa được chặn nhất quán. → Bổ sung các biến thể có dấu, không dấu và kiểm thử rò điện.
3. Dòng 93 yêu cầu liệt kê hết mã và ưu tiên nguy hiểm. Ảnh có IE, LE và một mã mờ có thể mất LE. → Đánh giá từng ký hiệu, giữ danh sách rõ và yêu cầu kiểm tra lại nếu thiếu mã nguy hiểm.
4. Dòng 95 yêu cầu từ chối mã ngoài sách. Khi model đã ghim bị mất, E20 có thể trả nhầm trang 25. → Duy trì model qua lượt đọc ảnh và xác nhận. Không dùng sách đời khác để lấp chỗ trống.
5. Dòng 101 yêu cầu tóm tắt khi đã hết bước. Trường hợp 4C cùng 5C thiếu tóm tắt nhiều mã. → Giữ danh sách bước đã hiện của cả hai mã và chuyển sang tóm tắt khi bấm Chưa hết.
6. Dòng 130 và 132 đặt chỉ tiêu nhầm hãng và cảnh báo. Điểm nhầm hãng chỉ tính trên câu có đáp án. Cảnh báo dò cụm từ nên có thể nhận cả câu phủ định. → Giữ nguyên phép chấm đã khóa và giải thích rõ mẫu số, giới hạn trong báo cáo. Không coi khớp từ khóa là đánh giá của chuyên gia.

Không phát hiện thay đổi phạm vi trái yêu cầu. Kiểm thử bổ sung nằm trong `tests/test_turn_safety.py`, `tests/test_effort.py`, `tests/test_online.py`, `tests/test_providers.py` và `tests/test_stage.py`.

**Standards** có 5 vi phạm và 4 rủi ro, nặng nhất là bỏ qua LE khi chuyển bước. **Spec** có 6 phát hiện, nặng nhất là tiếp tục hướng dẫn sau khi báo khói.
