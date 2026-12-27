<p align="center"><img src="src/web/mascot.svg" width="182" alt="Máy giặt và điều hòa của Nhà Mình"></p>

# Nhà Mình · Trợ lý thiết bị gia dụng

Hỏi bằng tiếng Việt, gửi ảnh bảng điều khiển hoặc tìm cách sử dụng máy. Nhà Mình kiểm tra hãng, loại thiết bị, model và mã hiển thị trước khi đưa ra từng bước xử lý. Mở **Nguồn** ở cuối câu trả lời để xem trang PDF đã đối chiếu.

Hỗ trợ **máy giặt Samsung, LG, Electrolux** và **điều hòa Panasonic, Daikin** trong [36 model](data/manifest.csv). Dữ liệu đã xử lý đi kèm gồm 10 sách, 131 mã hoặc trạng thái, 152 bản ghi theo ấn bản, 29 thẻ triệu chứng và 278 đoạn văn.

## Chạy trên Windows

Cần Python 3.12 x64 hoặc uv. Nếu dùng AI, cài và mở [LM Studio](https://lmstudio.ai/download) trước. Trong PowerShell, từ thư mục muốn giữ dự án, chạy hai lệnh sau bằng tài khoản có quyền đọc kho riêng.

```powershell
git clone https://github.com/maousekai/rag-thiet-bi.git
Set-Location rag-thiet-bi
```

Chọn một tệp để chạy. Nhấp đúp cũng được. Lần đầu cần mạng để cài gói Python vào `.venv-app`. Các lần sau dùng lại trên máy đó. Cửa sổ lệnh hiển thị trạng thái, Edge mở khi web sẵn sàng. Nhấn Ctrl+C trong cửa sổ chạy để dừng.

| Mở tệp | Dùng khi | Địa chỉ trên máy |
| --- | --- | --- |
| **`Mo_LM_Studio.cmd`** | Đọc ảnh và đối chiếu bằng Qwen3-VL-4B. Nếu thiếu bản phù hợp, chương trình tải khoảng 3 GB trọng số và nhập bản sao vào LM Studio. | [Mở chat](http://127.0.0.1:7861/) |
| `Mo_So_Tay.cmd` | Thử nhanh bằng BM25 và OCR, không cần tải Qwen. | [Mở chat](http://127.0.0.1:7860/) |
| `Mo_Online.cmd` | Mở cùng bản LM Studio qua Microsoft Dev Tunnels riêng tư. Xem [đăng nhập và tắt kết nối](docs/online.md). | Cổng web 7861 |
| `Mo_Ollama.cmd` | Đã có Ollama và đã chạy `ollama pull qwen3-vl:4b`. | [Mở chat](http://127.0.0.1:7862/) |
| `Mo_Qwen.cmd` | Windows x64 có hỗ trợ Vulkan. Chạy GGUF trực tiếp bằng llama.cpp. | [Mở chat](http://127.0.0.1:7863/) |

**Tra cứu theo ngữ nghĩa** dùng thêm BGE-M3. Chạy `Cai_BGE.cmd` một lần để tải bản ONNX lượng tử hóa và xây chỉ mục Chroma. Mở lại web sau khi hoàn tất. Trong **Cài đặt → Thông tin ứng dụng** có tên mô hình và phương pháp truy xuất thực tế. Git không lưu trọng số, chỉ mục, tài khoản hay địa chỉ online cá nhân.

## Thử trong một phút

1. Hỏi “Máy giặt báo 4C”, rồi chọn **Samsung**. Mở **Nguồn · trang 47** hoặc chọn **Chưa hết** để nhận thêm một bước.
2. Mở trò chuyện mới và chọn **Thử ảnh mẫu**. So sánh LG, T2512VBTB và DE trên ảnh với ba trường đã nhận diện. Chỉ xác nhận khi khớp. Thử kéo ảnh, dán ảnh hoặc nút dấu cộng để chụp từ điện thoại.
3. Chọn **Thiết bị của tôi** để lưu tên hãng và model hay dùng. Chọn **Trợ lý thiết bị → Tìm cách sử dụng** nếu muốn tìm một mục hướng dẫn, ví dụ vệ sinh lồng giặt.
4. Thử “LG LE” trong cuộc trò chuyện mới. Ứng dụng sẽ dừng phần tự xử lý. Nhấn **Tra thiết bị khác** để bắt đầu lại.

Trong **Cài đặt**, chọn sáng, tối hoặc theo hệ thống. Có bốn màu nhấn, ba cỡ chữ và nút bật tắt chuyển động. Mức xử lý dùng riêng cho từng lượt.

| Mức | Câu hỏi | Ảnh |
| --- | --- | --- |
| Nhanh | Mã, quy tắc và BM25 | OCR trên máy |
| Cân bằng | Bộ truy xuất đã cài, mô hình chọn nguồn nếu có | Mô hình thị giác, OCR dự phòng |
| Soát kỹ | Đối chiếu thêm với kết quả tìm bằng từ khóa | Khi có mô hình thị giác, so với OCR. Nếu hai mã khác nhau, yêu cầu kiểm tra lại. |

Đây là các cách xử lý của ứng dụng. Mọi mức đều ưu tiên cảnh báo và cần xác nhận ảnh. Câu trả lời dựa trên nội dung đã kiểm tra. Cần đối chiếu lại trên máy thật, đặc biệt khi thiếu model. Không dùng thử nghiệm này làm căn cứ duy nhất cho quyết định có nguy cơ về điện, cháy hoặc rò khí.

## Quyền riêng tư

- Mặc định, tin nhắn thường nằm trong phiên của thẻ trình duyệt. Có thể bật lưu trên máy cho tối đa 30 cuộc hội thoại, 120 tin mỗi cuộc. Trò chuyện tạm thời không xuất hiện trong lịch sử. Ảnh xem trước nằm trong bộ nhớ trang. Thông tin nhận dạng đã xác nhận có thể xuất hiện trong tin nhắn.
- Máy chủ chỉ giữ ngữ cảnh ngắn hạn của tối đa 160 lượt trong RAM để xác nhận và trả lời tiếp. Lượt cũ hết hiệu lực sau một giờ hoặc sớm hơn khi khởi động lại. Máy chủ không có tài khoản chat hay đồng bộ lịch sử giữa các máy. Xem thêm [phạm vi chia sẻ](docs/online.md).
- Khi dùng chế độ API tự cấu hình, câu hỏi và ảnh có thể được gửi đến nhà cung cấp. Kiểm tra nơi nhận và chính sách lưu dữ liệu trước khi bật. Che thông tin cá nhân, số sê-ri và mã QR trên tem máy.

## Kiểm thử và đánh giá

```powershell
.\.venv-app\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv-app\Scripts\python.exe -m pytest -q
.\.venv-app\Scripts\python.exe -m tools.check_web --port 7861
```

Lệnh cuối cần bản LM Studio đang mở. Dùng `--port 7860` với bản OCR. [Quy trình đo](docs/danh-gia.md) phân biệt bản web và thí nghiệm A–D đã khóa. Tập 30 câu dev dùng để điều chỉnh. Tập 70 câu test và 40 ảnh tổng hợp dành riêng cho phép đo cuối. Không chạy lại test để cải thiện điểm.

- [Dữ liệu và kiểm tra từng trang](docs/nguon.md) · [Giả định](ASSUMPTIONS.md) · [Đánh giá mã](docs/danh-gia-ma.md).
- [Tiến độ và kết quả](PROGRESS.md) · [Xử lý sự cố](ERRORS.md) · [Hướng dẫn cho AI phối hợp](agent.md).
- [Cấu hình Kaggle](kaggle/kernel/kernel-metadata.json) và [notebook](kaggle/kernel/run.ipynb) không kèm khóa.

## Xử lý sự cố

Nếu web chưa mở, giữ cửa sổ lệnh để xem lỗi. Kiểm tra đúng cổng, còn RAM và đã mở LM Studio. Với máy ít VRAM, có thể đặt `$env:RAG_LM_GPU='off'` trước khi chương trình nạp mô hình lần đầu. Dùng `Mo_So_Tay.cmd` nếu chỉ cần đối chiếu ngay một mã. Nếu đã đổi máy, tải mới mô hình và đăng nhập Dev Tunnels trên máy đó. Xem [các sự cố đã ghi nhận](ERRORS.md).
