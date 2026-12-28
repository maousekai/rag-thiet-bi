<p align="center"><img src="src/web/mascot.svg" width="158" alt="Máy giặt và điều hòa của Nhà Mình"></p>

# Nhà Mình · Trợ lý thiết bị gia dụng

Nhập mã lỗi, mô tả hiện tượng hoặc gửi ảnh bảng điều khiển bằng điện thoại. Nhà Mình trả lời bằng tiếng Việt, hướng dẫn từng bước và dẫn đến trang sách của hãng trong mục **Nguồn**.

## Mở web và chia sẻ bằng mã QR

**Máy mới** cần có Internet. Trước khi mở, hãy [kiểm tra EXE chưa ký số và thiết lập LM Studio](docs/windows.md).

1. **Trên máy Windows**, nhấp đúp [NhaMinh.exe](NhaMinh.exe).
2. Giữ **LM Studio · Qwen 4B** và **Tìm kiếm nâng cao**. Muốn dùng trên điện thoại, chọn **Link khách**. Nếu chỉ dùng tại chỗ, chọn **Chỉ máy này**. Nhấn **Chạy đầy đủ**.
3. **Trên máy tính**, chat mở trong Edge. Nếu đã đóng thẻ, nhấn **Mở chat trong Edge**.
4. **Trên điện thoại hoặc máy khác**, quét mã QR hoặc mở đường dẫn lấy từ **Sao chép link**. Link khách dùng được qua 4G, không cần cùng Wi-Fi hay tài khoản. Nếu cửa sổ ghi **Link khách · Microsoft**, lần đầu có thể cần nhấn **Continue**.
5. Giữ cửa sổ Nhà Mình mở và máy có mạng, không để máy ngủ. Có thể thu nhỏ cửa sổ. Khi dùng xong, nhấn **Tắt hệ thống** hoặc đóng Nhà Mình để dừng web và ngắt liên kết. Chỉ đóng thẻ Edge thì web vẫn chạy.

**Ai có link khách hoặc ảnh QR đều có thể chat.** Chỉ gửi cho người bạn tin cậy. Tin nhắn và ảnh đi qua Cloudflare hoặc Microsoft như ghi cạnh mã. **Ngắt link** dừng chia sẻ nhưng giữ web trên máy. Khi bật lại, dùng mã mới. Xem [cách giới hạn truy cập, dùng Microsoft riêng tư và xử lý lỗi kết nối](docs/online.md).

## Thử một câu hỏi

- Gõ “Máy giặt báo 4C”, chọn **Samsung** rồi mở **Nguồn · trang 47**. Nếu đã thử bước đầu mà máy vẫn báo lỗi, nhấn **Chưa hết**.
- Trong trò chuyện mới, chọn **Thử ảnh mẫu**. Đối chiếu hãng **LG**, model **T2512VBTB** và mã **DE** trước khi xác nhận. Với ảnh của bạn, che số sê-ri, mã QR trên tem và thông tin cá nhân.
- Chọn **Thiết bị của tôi** để lưu máy hay dùng. Mở **Trợ lý thiết bị → Tìm cách sử dụng** khi cần tìm một mục trong sách, chẳng hạn cách vệ sinh lồng giặt.

Khi có dấu hiệu nguy hiểm, ngừng tự xử lý. Ví dụ, với **LG LE**, ứng dụng yêu cầu dừng. Dùng **Tra thiết bị khác** để bắt đầu lại với máy khác. Đây là công cụ tra cứu thử nghiệm. Luôn đối chiếu với máy thật và hướng dẫn của hãng.

## Tùy chỉnh cuộc trò chuyện

Trong **Cài đặt**, chọn mức xử lý, chế độ sáng tối, màu nhấn, cỡ chữ hoặc hiệu ứng chuyển động. **Nhịp trả lời tự nhiên** giữ dòng “Đang suy nghĩ” khoảng 2,3 giây nếu có kết quả sớm. Tắt tùy chọn này để xem ngay khi có kết quả. Cảnh báo nguy hiểm luôn bỏ qua thời gian chờ thêm.

| Mức xử lý | Câu hỏi | Ảnh |
| --- | --- | --- |
| Nhanh | Tra mã và từ khóa bằng BM25 | Đọc chữ trên máy bằng OCR |
| Cân bằng | Tra cứu theo cấu hình đã cài, dùng mô hình chọn nguồn nếu có | Dùng mô hình thị giác nếu có, OCR dự phòng |
| Soát kỹ | Đối chiếu thêm với kết quả tìm theo từ khóa | So sánh mô hình thị giác với OCR nếu có cả hai, yêu cầu kiểm tra lại khi mã khác nhau |

Mọi mức đều ưu tiên cảnh báo và chờ xác nhận mã đọc từ ảnh. Mở **Cài đặt → Thông tin ứng dụng** để xem máy đang chạy chế độ nào và có dùng BGE-M3 hay không.

## Lịch sử và dữ liệu

Mặc định, lịch sử chỉ nằm trong phiên của thẻ trình duyệt. **Lưu lịch sử trên máy** giữ tối đa 30 cuộc trò chuyện, mỗi cuộc 120 tin. Trò chuyện tạm thời không vào lịch sử. Ảnh xem trước chỉ nằm trong bộ nhớ trang, nhưng chữ nhận diện từ ảnh có thể còn trong tin nhắn. Mỗi trình duyệt và địa chỉ web có lịch sử riêng.

Máy chủ giữ ngữ cảnh của tối đa 160 lượt trong RAM để xác nhận ảnh và chuyển bước. Lượt cũ hết hiệu lực sau một giờ, khi bị thay thế hoặc khi khởi động lại. Nếu trang báo hết hạn, gửi lại câu hỏi hoặc ảnh.

## Xử lý sự cố

Nếu chưa mở được chat, đọc thông báo trong cửa sổ Nhà Mình. Muốn tra mã trước khi cài LM Studio, chọn **Gọn nhẹ · OCR** rồi nhấn **Khởi chạy**. Xem [lỗi khi khởi động trên Windows](docs/windows.md#xử-lý-sự-cố) hoặc [lỗi khi mở link trên điện thoại](docs/online.md#điện-thoại-chưa-vào-được).

## Phạm vi và tài liệu

Hỗ trợ **máy giặt Samsung, LG, Electrolux** và **điều hòa Panasonic, Daikin** thuộc [36 model đã đối chiếu](data/manifest.csv). Dữ liệu gồm 10 sách, 131 mã hoặc trạng thái, 152 bản ghi theo ấn bản, 29 thẻ triệu chứng và 278 đoạn văn. Số trang tính từ bìa tệp PDF.

- [Chọn cách chạy trên Windows](docs/windows.md#chọn-cách-chạy-khác) · [Chạy từ mã nguồn, kiểm thử và dựng EXE](docs/windows.md#dành-cho-người-phát-triển).
- [Nguồn dữ liệu](docs/nguon.md) · [Giả định](ASSUMPTIONS.md) · [Quyết định an toàn](docs/adr/0001-an-toan.md) · [Rà soát mã](docs/danh-gia-ma.md).
- [Tiến độ và kết quả](PROGRESS.md) · [Quy trình đánh giá](docs/danh-gia.md) · [Sổ sự cố](ERRORS.md) · [Bàn giao cho AI](agent.md).

## Kết quả đo

[Cấu hình D](docs/danh-gia.md) đạt **6/6 ngưỡng** trên Kaggle. Đúng 49/49 câu có nguồn, xử lý đúng 21/21 câu thiếu thông tin hoặc ngoài tài liệu và cảnh báo đủ 21/21 câu nguy hiểm. Đọc đúng 39/40 mã trên ảnh tổng hợp. Xem [báo cáo](results/report.md) hoặc tải [bảng đối chiếu HTML](results/dashboard.html) về mở trong trình duyệt.

**Ảnh trên Internet cho kết quả thấp hơn.** Với 22 ảnh từ các trang công khai, bản Windows ở mức Cân bằng đọc đúng 11/18 ảnh có mã và yêu cầu chụp lại cả 4 ảnh không có mã. Riêng 12 ảnh bảng điều khiển, đúng 6/12. Xem [nguồn và kết quả từng lần thử](docs/anh-thuc-te.md). Luôn đối chiếu mã trước khi xác nhận.

Các phép đo A–D dùng [notebook riêng](kaggle/kernel/run.ipynb) và [cấu hình Kaggle](kaggle/kernel/kernel-metadata.json). Chỉ điều chỉnh trên 30 câu dev. Giữ riêng 70 câu test và 40 ảnh tổng hợp cho phép đo cuối theo bản đã khóa.
