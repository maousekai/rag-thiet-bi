# Quyết định triển khai

## Ứng dụng v2

Bản Windows và web chat dùng thêm [19 sách tiếng Việt](docs/tai-lieu-mo-rong.md). Tổng cộng 29 sách của 5 hãng, 93 model. Phạm vi thay đổi theo từng mục, không giả định mọi máy của cùng hãng dùng chung mã. Bộ 10 sách, cấu hình chấm và điểm Kaggle được giữ nguyên.

[Ảnh toàn cảnh](docs/anh-v2.md) cung cấp gợi ý về loại thiết bị, không xác minh nhà sản xuất, model, trạng thái lỗi hay độ an toàn. Hai mô hình huấn luyện thêm phục vụ nhận loại máy và ký tự. Khi không đủ căn cứ, yêu cầu ảnh rõ hơn hoặc nhập tay. Mọi kết quả từ ảnh đều phải qua xác nhận.

GitHub công khai mã nguồn, dữ liệu tra cứu đã xử lý và EXE. Trọng số của bộ nhận ảnh chỉ kèm tệp trên Releases. Tệp cài không mang theo liên kết máy chủ hay tài khoản người phát hành. Gói nộp và Git không chứa PDF, ảnh chụp hay trọng số. Dữ liệu đã xử lý vẫn có trích đoạn tài liệu. Không giả định việc công khai kho cấp quyền tái phân phối tài liệu của hãng.

## Phạm vi bộ đánh giá gốc

Bản tóm tắt đặt mục tiêu 3 hãng, 10–15 tài liệu, khoảng 50–60 câu và 30 ảnh, giao diện Streamlit. PLAN.md nêu rõ 5 hãng, 100 câu, 40 ảnh và Gradio. Tôi chọn Gradio, 5 hãng và cỡ tập lớn hơn. Bộ gốc lấy dữ liệu từ 10 PDF khác nhau theo SHA-256, gồm 5 nguồn ban đầu và 5 sách Electrolux bổ sung. Việc có nhiều sách của một hãng giúp thử lọc đúng đời máy nhưng làm phân bố hãng không đều.

Thư viện chỉ bao phủ máy giặt Samsung, LG, Electrolux và điều hòa Panasonic, Daikin trong [danh mục](data/manifest.csv). Số trang tính từ bìa tệp PDF, kể cả khi số in trên giấy khác hoặc sách có hai ngôn ngữ. Tên sách hiển thị lấy model đại diện của ấn bản. Các model được liệt kê trong danh mục dữ liệu và mục Chọn thiết bị. Giao diện chat chỉ hiện tài liệu khi người dùng mở phần Nguồn.

## Thông tin còn thiếu

- Nếu chỉ có mã, yêu cầu hãng. Nếu có model đã biết, suy ra hãng từ danh mục. Hãng, loại máy hoặc model xung đột dẫn tới từ chối. Model không thuộc danh mục cần đối chiếu với hãng.
- Khi có mã Electrolux nhưng chưa biết model, tìm ấn bản có mã theo thứ tự danh mục. Ứng dụng nêu rõ dòng máy tham khảo và đề nghị nhập tem. Khi đã có model, không tìm sang sách khác.
- Với EWF8025DGWA, trang của nhà sản xuất trỏ đến PDF có bìa EWF7525DGWA. Giữ liên hệ do hãng công bố, kèm cảnh báo khi tra theo model. [Trang sản phẩm](https://www.electrolux.vn/thiet-bi/may-giat/ewf8025dgwa/) và [bảng khắc phục sự cố](https://www.electrolux.vn/globalassets/5-support/manuals/vi-vn/ewf8025dgwa-troubleshooting_guide-vi-vn.pdf).
- Không dùng ảnh để kết luận máy hỏng. Mọi mã từ ảnh phải qua xác nhận. Đèn nháy do người dùng mô tả. Không đếm nháy từ một ảnh tĩnh.
- Khi chỉ biết hiện tượng, mã trả về là gợi ý cần đối chiếu. Nút tìm trang dẫn đến mục trong sách. Các đoạn tự do trong sách không được đưa thẳng vào quy trình sửa máy.

## Truy cập từ điện thoại

Chủ máy đã chọn cách chia sẻ tạm bằng link hoặc QR cho người không có tài khoản. Chế độ Link khách tạo đường dẫn tới giao diện giới hạn, dùng một mã mời riêng cho mỗi lần chia sẻ. Nếu đường Cloudflare chưa nối được, có thể dùng Microsoft Dev Tunnels đã đăng nhập trên máy chủ với đường khách mới. Microsoft có thể hiển thị nút Continue. Khi ngắt, mã mời và cookie không còn cho phép gửi tin. Trình duyệt có thể còn giữ tin cũ. Mất điện, máy ngủ hay nhà cung cấp gián đoạn có thể làm kết nối dừng sớm.

Giữ chế độ Microsoft riêng tư cho nhu cầu vào bằng tài khoản. Máy mới mặc định chỉ chạy cục bộ, lần sau nhớ cách chia sẻ đã chọn. Xem [hướng dẫn](docs/online.md).

## An toàn

Quy tắc nguy hiểm và kiểm thử chuẩn yêu cầu dừng với lỗi động cơ LG LE. Ví dụ thử lại sau 30 phút trong kế hoạch mâu thuẫn với quy tắc này. Ưu tiên dừng, không hướng dẫn chạy lại. Dùng LG DE để minh họa mức thử một bước. Xem [quyết định an toàn](docs/adr/0001-an-toan.md).

Khi có dấu hiệu rò khí, ứng dụng yêu cầu ra nơi an toàn và tránh thao tác công tắc trong vùng có khí. Trường hợp khói, giật điện hoặc nước gần ổ điện được xử lý trước mọi tra cứu. Số khẩn cấp trong giao diện áp dụng tại Việt Nam. Cảnh báo do phần mềm đặt riêng, không coi là lời trích của từng hãng.

## Mô hình và phép đo

- Bản nhanh chạy BM25 nếu chưa tải chỉ mục. Có BGE-M3 lượng tử hóa thì tự động bổ sung tìm kiếm vector. OCR dùng RapidOCR. Bản Qwen trên Windows dùng trọng số Q4_K_M và bộ chiếu ảnh Q8_0 để phù hợp GPU 4 GB. Bản Kaggle dùng Qwen3-VL-4B-Instruct FP16 qua Transformers và BGE-M3 gốc.
- A trả lời trực tiếp. B dùng vector. C thêm BM25 qua RRF. D bổ sung lọc metadata, ưu tiên mã và hỗ trợ nhận diện nhóm triệu chứng. B, C và D cùng kiểm chứng câu trả lời từ bản ghi an toàn. D có nhiều thay đổi đồng thời nên chênh lệch với C không tách riêng tác dụng từng quy tắc.
- Chấm câu trong sách bằng mã, đúng ấn bản, số trang và toàn bộ từ khóa chuẩn hóa. Với thẻ hiện tượng không gắn mã, yêu cầu mã rỗng. Hai loại thiếu thông tin được chấm riêng. Điểm ảnh là mã nhận được trước xác nhận. Không thay ký tự để làm tăng điểm đọc ảnh.
- Câu hỏi do AI sinh từ phạm vi tài liệu. Mẫu có chung nguồn, cách diễn đạt và mẫu thiết bị với dữ liệu đã biên soạn. Đây là phép thử chức năng nội bộ. Cần kiểm chứng thêm bằng câu hỏi thực, ảnh máy thật có sự đồng ý và đánh giá của kỹ thuật viên trước khi đưa vào vận hành ngoài thực tế.
