<p align="center"><img src="src/web/mascot.svg" width="158" alt="Máy giặt và điều hòa của Nhà Mình"></p>

# Nhà Mình · Trợ lý thiết bị gia dụng

[**Tải Nhà Mình v2.1 cho Windows x64**](https://github.com/maousekai/rag-thiet-bi/releases/download/v2.1.0/NhaMinh-v2.1.exe) · [Thông tin phát hành và SHA-256](https://github.com/maousekai/rag-thiet-bi/releases/tag/v2.1.0) · [Hướng dẫn mở lần đầu](docs/windows.md)

Nhập mã lỗi, kể hiện tượng, hỏi cách dùng hoặc gửi ảnh cả máy. Nhà Mình trả lời bằng tiếng Việt, hướng dẫn từng bước và dẫn đến trang sách của hãng trong mục **Nguồn**.

**Chưa biết tên máy?** Chọn **Nhận diện từ ảnh**, chụp trọn máy rồi gửi. Hoặc vào **Chọn thiết bị → Tên thiết bị** để chọn loại máy, chưa cần biết hãng. Để xem ảnh sản phẩm và tài liệu, mở **+ → Tìm ảnh và hướng dẫn**. Có thể thử nhập `EWF1124D3EC` vào chat.

[Danh mục 2.1](docs/anh-v21.md) có 463 mã máy, 407 đường dẫn ảnh và 161 PDF khác nhau đã mở để kiểm tra. Có 130 mã được liên kết thẳng tới trang xử lý sự cố. Hướng dẫn từng bước sử dụng 29 ấn bản cho 93 mã đã đối chiếu. Ảnh chỉ giúp gợi ý loại máy. Hãy kiểm tra tem trước khi sử dụng hướng dẫn riêng của một phiên bản.

## Mở web và chia sẻ bằng mã QR

**Máy mới** cần có Internet. Trước khi mở, hãy [kiểm tra EXE chưa ký số và thiết lập LM Studio](docs/windows.md).

1. **Trên máy Windows**, mở **NhaMinh-v2.1.exe** tải ở trên. Bản này kèm bộ nhận loại máy và đọc màn hình. Tệp [NhaMinh.exe](NhaMinh.exe) trong mã nguồn và ZIP nộp bài không kèm trọng số.
2. Giữ **LM Studio · Qwen 4B** và **Tìm kiếm nâng cao**. Muốn dùng trên điện thoại, chọn **Link khách**. Nếu chỉ dùng tại chỗ, chọn **Chỉ máy này**. Nhấn **Chạy đầy đủ**.
3. **Trên máy tính**, chat mở trong Edge. Nếu đã đóng thẻ, nhấn **Mở chat trong Edge**.
4. **Trên điện thoại hoặc máy khác**, quét mã QR hoặc mở đường dẫn lấy từ **Sao chép link**. Link khách dùng được qua 4G, không cần cùng Wi-Fi hay tài khoản. Nếu cửa sổ ghi **Link khách · Microsoft**, lần đầu có thể cần nhấn **Continue**.
5. Giữ cửa sổ Nhà Mình mở và máy có mạng, không để máy ngủ. Có thể thu nhỏ cửa sổ. Khi dùng xong, nhấn **Tắt hệ thống** hoặc đóng Nhà Mình để dừng web và ngắt liên kết. Chỉ đóng thẻ Edge thì web vẫn chạy.

**Ai có link khách hoặc ảnh QR đều có thể chat.** Chỉ gửi cho người bạn tin cậy. Tin nhắn và ảnh đi qua Cloudflare hoặc Microsoft như ghi cạnh mã. **Ngắt link** dừng chia sẻ nhưng giữ web trên máy. Khi bật lại, dùng mã mới. Xem [cách giới hạn truy cập, dùng Microsoft riêng tư và xử lý lỗi kết nối](docs/online.md).

## Thử một câu hỏi

- Gõ “Máy giặt báo 4C”, chọn **Samsung** rồi mở **Nguồn · trang 47**. Nếu đã thử bước đầu mà máy vẫn báo lỗi, nhấn **Chưa hết**.
- Gõ tiếp “Mình mở vòi rồi mà vẫn chưa hết” để chuyển bước. Có thể hỏi “Vì sao lại bị vậy?” hoặc nhờ nhắc lại bước vừa làm.
- Gửi ảnh chụp cả máy để xác định kiểu cửa hoặc loại máy. Khi mã quá nhỏ, chọn **Khoanh mã** trên ảnh trước khi gửi hoặc chụp gần màn hình. Ảnh toàn cảnh không đủ để kết luận máy hỏng.
- Trong trò chuyện mới, chọn **Nhận diện từ ảnh → Thử ảnh mẫu LG**. Đối chiếu hãng **LG**, model **T2512VBTB** và mã **DE** trước khi xác nhận. Với ảnh của bạn, che số sê-ri, mã QR trên tem và thông tin cá nhân.
- Chọn **Thiết bị của tôi** để lưu máy hay dùng. Mở **Trợ lý thiết bị → Tìm cách sử dụng** khi cần tìm một mục trong sách, chẳng hạn cách vệ sinh lồng giặt.

Khi có dấu hiệu nguy hiểm, ngừng tự xử lý. Ví dụ, với **LG LE**, ứng dụng yêu cầu dừng. Dùng **Tra thiết bị khác** để bắt đầu lại với máy khác. Đây là công cụ tra cứu thử nghiệm. Luôn đối chiếu với máy thật và hướng dẫn của hãng.

## Tùy chỉnh cuộc trò chuyện

Trong **Cài đặt**, chọn mức xử lý, chế độ sáng tối, màu nhấn, cỡ chữ hoặc hiệu ứng chuyển động. **Nhịp trả lời tự nhiên** giữ dòng “Đang suy nghĩ” khoảng 2,3 giây nếu có kết quả sớm. Tắt tùy chọn này để xem ngay khi có kết quả. Cảnh báo nguy hiểm luôn bỏ qua thời gian chờ thêm.

| Mức xử lý | Câu hỏi | Ảnh |
| --- | --- | --- |
| Nhanh | Tra mã và từ khóa bằng BM25 | Đọc chữ tại chỗ, dùng thêm bộ nhận ảnh nếu có |
| Cân bằng | Tra cứu theo cấu hình đã cài, dùng mô hình chọn nguồn nếu có | Kết hợp nhận loại máy, đọc ký tự và mô hình thị giác khi cần |
| Soát kỹ | Đối chiếu thêm với kết quả tìm theo từ khóa | So sánh mô hình thị giác với OCR nếu có cả hai, yêu cầu kiểm tra lại khi mã khác nhau |

Mọi mức đều ưu tiên cảnh báo và chờ xác nhận mã đọc từ ảnh. Mở **Cài đặt → Thông tin ứng dụng** để xem máy đang chạy chế độ nào và có dùng BGE-M3 hay không.

## Lịch sử và dữ liệu

Mặc định, lịch sử chỉ nằm trong phiên của thẻ trình duyệt. **Lưu lịch sử trên máy** giữ tối đa 30 cuộc trò chuyện, mỗi cuộc 120 tin. Trò chuyện tạm thời không vào lịch sử. Ảnh xem trước chỉ nằm trong bộ nhớ trang, nhưng chữ nhận diện từ ảnh có thể còn trong tin nhắn. Mỗi trình duyệt và địa chỉ web có lịch sử riêng.

Máy chủ giữ ngữ cảnh của tối đa 160 lượt trong RAM để xác nhận ảnh và chuyển bước. Lượt cũ hết hiệu lực sau một giờ, khi bị thay thế hoặc khi khởi động lại. Nếu trang báo hết hạn, gửi lại câu hỏi hoặc ảnh.

## Xử lý sự cố

Nếu chưa mở được chat, đọc thông báo trong cửa sổ Nhà Mình. Muốn tra mã trước khi cài LM Studio, chọn **Gọn nhẹ · OCR** rồi nhấn **Khởi chạy**. Xem [lỗi khi khởi động trên Windows](docs/windows.md#xử-lý-sự-cố) hoặc [lỗi khi mở link trên điện thoại](docs/online.md#điện-thoại-chưa-vào-được).

## Phạm vi và tài liệu

Hỗ trợ **máy giặt Samsung, LG, Electrolux** và **điều hòa Panasonic, Daikin** thuộc **93 model**. [Bộ gốc](data/manifest.csv) và [thư viện bổ sung](docs/tai-lieu-mo-rong.md) có 29 sách, 153 cặp hãng và mã, 597 dòng mã theo sách và 469 mục hướng dẫn. Mỗi dòng máy có phạm vi hỗ trợ riêng. Số trang tính từ bìa tệp PDF.

- [Chọn cách chạy trên Windows](docs/windows.md#chọn-cách-chạy-khác) · [Chạy từ mã nguồn, kiểm thử và dựng EXE](docs/windows.md#dành-cho-người-phát-triển).
- [Nguồn dữ liệu](docs/nguon.md) · [Giả định](ASSUMPTIONS.md) · [Quyết định an toàn](docs/adr/0001-an-toan.md) · [Rà soát mã](docs/danh-gia-ma.md).
- [Tiến độ và kết quả](PROGRESS.md) · [Quy trình đánh giá](docs/danh-gia.md) · [Sổ sự cố](ERRORS.md) · [Bàn giao cho AI](agent.md).

## Kết quả đo

[Cấu hình D](docs/danh-gia.md) đạt **6/6 ngưỡng** trên Kaggle. Đúng 49/49 câu có nguồn, xử lý đúng 21/21 câu thiếu thông tin hoặc ngoài tài liệu và cảnh báo đủ 21/21 câu nguy hiểm. Đọc đúng 39/40 mã trên ảnh tổng hợp. Xem [báo cáo](results/report.md) hoặc tải [bảng đối chiếu HTML](results/dashboard.html) về mở trong trình duyệt.

**Nhận loại thiết bị v2.1.** Trong 75 ảnh để riêng, số ảnh đúng nhóm tăng từ 58 lên 60. Đúng kiểu cửa máy giặt 28/30, dàn lạnh 9/15 và điều khiển 15/15. Loại đúng 8/15 ảnh ngoài phạm vi. Có 4 ảnh bị gợi ký hiệu. Ảnh sản phẩm trên nền trơn còn dễ nhận nhầm. [Xem bộ ảnh, giới hạn và cách tái tạo](docs/anh-v21.md).

**Phép đo riêng của v2.0 trên bộ ảnh trước.** Ở mức Cân bằng, ứng dụng nhận đúng 10/10 kiểu cửa máy giặt, 3/3 điều hòa và loại đúng 4/4 ảnh đối chứng. Đọc trọn mã ở 14/20 ảnh bảng điều khiển thật, so với 10/20 ở bản cũ. Một trong bốn ảnh không có mã bị gợi ý nhầm. Luôn kiểm tra trước khi xác nhận. [Xem phép đo, dữ liệu và giới hạn](docs/anh-v2.md).

**Hội thoại v2.** Trong 46 hội thoại thử nghiệm, 99/100 lượt có đúng trang được yêu cầu và 23/23 tình huống cần dừng đã được chặn. Đây là các kịch bản phát triển có chủ đích. Kết quả Kaggle ở trên chỉ áp dụng cho bộ gốc.

Các phép đo A–D dùng [notebook riêng](kaggle/kernel/run.ipynb) và [cấu hình Kaggle](kaggle/kernel/kernel-metadata.json). Chỉ điều chỉnh trên 30 câu dev. Giữ riêng 70 câu test và 40 ảnh tổng hợp cho phép đo cuối theo bản đã khóa.
