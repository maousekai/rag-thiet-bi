# Mở Nhà Mình trên Windows

Máy chạy ứng dụng cần Windows 10 hoặc 11 x64, .NET Framework 4.8, một thư mục có quyền ghi và Internet cho lần cài đầu. Người dùng điện thoại chỉ cần [mở link hoặc quét mã QR](online.md).

## Nếu đã có Nhà Mình

Khi sẵn sàng đổi phiên, nhấn **Tắt hệ thống** trước khi mở bản mới. Mã QR cũ sẽ hết hiệu lực. Trong trang chat mới, kiểm tra có nút **Nhận diện từ ảnh** và **+ → Tìm ảnh và hướng dẫn**. Xem [cách chụp khi chưa biết mã máy](anh-v21.md).

## Lần đầu trên máy mới

1. Tải [NhaMinh-v2.1.exe](https://github.com/maousekai/rag-thiet-bi/releases/download/v2.1.0/NhaMinh-v2.1.exe) từ [bản phát hành v2.1.0](https://github.com/maousekai/rag-thiet-bi/releases/tag/v2.1.0). Chỉ cần tải một tệp. **EXE chưa ký số**, hãy [đối chiếu SHA-256](#kiểm-tra-sha-256) trước khi mở. Giữ nguyên các tính năng bảo vệ của Windows.
2. Để dùng bản đầy đủ, cài [LM Studio](https://lmstudio.ai/download), mở một lần và hoàn tất thiết lập. Nếu chỉ cần tra mã trên máy, có thể bỏ qua bước này và chọn **Gọn nhẹ · OCR**.
3. Nhấp đúp **NhaMinh-v2.1.exe**. Chọn **LM Studio · Qwen 4B** và bật **Tìm kiếm nâng cao**. Muốn cho người khác vào, chọn **Link khách**. Chọn **Chỉ máy này** nếu muốn giữ web trong máy.
4. Nhấn **Chạy đầy đủ**. Lần đầu cần đợi tải các thành phần còn thiếu và tạo chỉ mục. Khi chat mở trong Edge, vào **Cài đặt → Thông tin ứng dụng** để kiểm tra có **LM Studio** và **BGE-M3 Q8 và BM25**.
5. Khi chia sẻ, đợi mã QR xuất hiện trong **Nhà Mình**. Nhấn vào mã để phóng to hoặc **Lưu ảnh QR**. Điện thoại có thể quét mã hoặc mở đường dẫn lấy từ **Sao chép link**. Địa chỉ `127.0.0.1` trong Edge chỉ dùng trên máy chủ. Xem [hướng dẫn điện thoại](online.md).

## Mở lại và tắt ứng dụng

Máy mới mặc định **Chỉ máy này**. Nhà Mình nhớ cách chia sẻ trong `work\sharing-mode.txt`. Lần sau mở **Nhà Mình**, kiểm tra lựa chọn rồi nhấn **Chạy đầy đủ**. Mỗi phiên khách được cấp mã mới.

- **Giữ web chạy** bằng cách để máy bật, có mạng và không ngủ. Bạn có thể thu nhỏ Nhà Mình hoặc đóng thẻ Edge. Nhấn **Mở chat trong Edge** để mở lại.
- **Ngắt link** dừng chia sẻ và chuyển về **Chỉ máy này**. Để đổi QR, chờ ngắt xong rồi chọn lại **Link khách**.
- **Tắt hệ thống** hoặc đóng cửa sổ Nhà Mình để dừng web và link. LM Studio, mô hình đang bận hoặc dịch vụ có sẵn trên máy có thể vẫn chạy.

### Mở nhanh từ Desktop

Nếu đã có biểu tượng **Nhà Mình** trên Desktop, nhấp đúp để chạy ngay với LM Studio, tìm kiếm nâng cao và lựa chọn chia sẻ đã lưu. Nếu Nhà Mình đang chạy, thao tác này chỉ đưa cửa sổ hiện có ra trước.

Trên máy khác có thể tạo lối tắt tới `NhaMinh-v2.1.exe` và thêm `--start` sau đường dẫn trong ô **Target**. Muốn chọn cấu hình trước khi chạy, mở trực tiếp tệp EXE. Nếu phiên trước đã bấm **Ngắt link**, hãy chọn lại **Link khách** khi muốn cấp QR mới.

## Kiểm tra SHA-256

Mở PowerShell tại thư mục đã tải. Với **NhaMinh-v2.1.exe** (104.203.776 byte, có bộ nhận ảnh), chạy lệnh dưới đây. Kết quả phải khớp đủ 64 ký tự trong [ghi chú phát hành](https://github.com/maousekai/rag-thiet-bi/releases/tag/v2.1.0).

```powershell
Get-FileHash -LiteralPath .\NhaMinh-v2.1.exe -Algorithm SHA256
```

SHA-256 của bản v2.1.0 là `b2722ce9aaa7397ed81cd0bdbaf90914f378313e95797f13890fbb760f0d06ad`. Nếu khác, dừng lại và kiểm tra nguồn tải. Mã băm cho biết tệp có khớp bản công bố hay không. Tệp chưa có chữ ký số để xác thực nhà phát hành.

**Bản nguồn và ZIP nộp bài** chứa [NhaMinh.exe](../NhaMinh.exe) nhỏ hơn. Bản này có mã băm riêng tại `exe_sha256` trong [desktop/checksums.json](../desktop/checksums.json), không dùng để đối chiếu tệp từ Releases. Khi bật tìm kiếm nâng cao, ứng dụng có thể tải CLIP nếu thiếu. Chỉ tải CLIP sẽ thiếu hai mô hình đã huấn luyện. Muốn có đủ khả năng nhận ảnh v2, dùng bản từ Releases.

Nếu đã tải cả kho mã, có thể so tự động từ thư mục gốc.

```powershell
$expected = (Get-Content -LiteralPath .\desktop\checksums.json -Raw -Encoding UTF8 | ConvertFrom-Json).exe_sha256
$actual = (Get-FileHash -LiteralPath .\NhaMinh.exe -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw "SHA-256 không khớp. Dừng tại đây." }
"SHA-256 khớp"
```

## Lần đầu tải những gì?

Tệp EXE có sẵn Python 3.12.10 x64, pip, mã ứng dụng và dữ liệu tra cứu đã xử lý. Bạn không cần cài Python hay chạy lệnh để mở web. Các thành phần dưới đây chỉ tải khi cần.

| Thành phần | Khi nào cần | Dữ liệu tải về |
| --- | --- | --- |
| Thư viện Windows | Lần đầu chuẩn bị bộ chạy | 107 gói được ghim phiên bản và kiểm tra SHA-256 bằng [tệp khóa](../desktop/requirements-win64.lock) |
| BGE-M3 | Bật **Tìm kiếm nâng cao** | Khoảng 587 MB để tra cứu theo nghĩa và từ khóa |
| Qwen3-VL-4B-Instruct và bộ chiếu ảnh | LM Studio chưa có bản phù hợp hoặc dùng Qwen trực tiếp | Khoảng 3 GB. Khi nhập vào LM Studio, máy còn cần chỗ cho một bản sao |
| `cloudflared` cho Windows x64 | Chọn **Link khách** | Khoảng 56 MB từ [Cloudflare 2026.12.2](https://github.com/cloudflare/cloudflared/releases/tag/2026.12.2), kiểm tra SHA-256 trước khi chạy |
| Microsoft Dev Tunnels CLI | Dùng **Microsoft riêng tư** hoặc dự phòng khi Cloudflare không tạo được link khách | Chủ máy [cài và đăng nhập riêng](online.md#các-lựa-chọn-khác) khi cần |

Ứng dụng ưu tiên dùng lại `work` của dự án cùng phiên bản, kể cả khi mở bản sao EXE ở chỗ khác trên máy. Nếu chưa có dự án phù hợp, dữ liệu nằm trong `%LOCALAPPDATA%\NhaMinh\app-…\work`. Đổi máy hoặc đổi bản có thể cần tải lại. Giữ `work`, trọng số, PDF, khóa, ảnh cá nhân và mã QR ngoài Git và gói bàn giao.

## Chọn cách chạy khác

Dừng hệ thống rồi chọn trong **Cách chạy**. Nút bắt đầu có thể đổi thành **Khởi chạy**. Chọn LM Studio nếu muốn dùng **Microsoft riêng tư**.

| Cách chạy | Chuẩn bị trên máy chủ | Cổng web cục bộ |
| --- | --- | --- |
| **LM Studio · Qwen 4B** | Hoàn tất thiết lập LM Studio. Ứng dụng dùng Qwen3-VL-4B để đọc ảnh và chọn nguồn. | 7861 |
| **Gọn nhẹ · OCR** | Đọc chữ trên ảnh và tra cứu theo từ khóa. Tắt **Tìm kiếm nâng cao** nếu muốn bỏ qua BGE-M3. | 7860 |
| **Ollama · Qwen 4B** | Mở Ollama và chạy `ollama pull qwen3-vl:4b` trước. [Chi tiết mô hình](https://ollama.com/library/qwen3-vl:4b). | 7862 |
| **Qwen trực tiếp · GGUF** | Cần Vulkan. Ứng dụng cài thêm [bộ chạy llama.cpp](../desktop/requirements-gguf.lock) và kiểm tra tệp GGUF. | 7863 |

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
| --- | --- |
| Chưa cài xong thư viện | Kiểm tra Internet, dung lượng trống và quyền ghi thư mục. Nhấn **Chạy lại** khi đã khắc phục. |
| Không nạp được mô hình | Mở LM Studio, kiểm tra bộ chạy llama.cpp, mô hình hỗ trợ ảnh và cổng API mặc định 1234. Có thể chọn **Gọn nhẹ · OCR** để tra trước. |
| Không lấy được BGE-M3 | Kiểm tra mạng hoặc tắt **Tìm kiếm nâng cao** để dùng từ khóa. Bật lại sau khi kết nối ổn định. |
| Báo cổng đang được dùng | Dừng phiên Nhà Mình cũ hoặc chọn cách chạy khác. Không tắt tiến trình lạ. |
| Máy báo đang chạy nhưng không thấy thẻ chat | Nhấn **Mở chat trong Edge**. Nếu trình duyệt chưa mở, nhập địa chỉ cục bộ hiện trong cửa sổ ứng dụng. |
| Chat trên máy hoạt động, điện thoại chưa vào được | Xem [kiểm tra link, QR, tài khoản và mạng](online.md#điện-thoại-chưa-vào-được). |

Nếu cần báo sự cố, ghi cách chạy, cổng, tên mô hình và thông báo đã che thông tin riêng. Xem [sổ xử lý sự cố](../ERRORS.md) để đối chiếu.

## Dành cho người phát triển

### Tự chạy và lưu QR một lần

Chạy một lần với **Link khách** rồi đóng cửa sổ Nhà Mình để giữ lựa chọn đó. Mở PowerShell tại thư mục chứa EXE. Dùng `.\NhaMinh-v2.1.exe --start` để chạy ngay hoặc thêm `--save-qr` để lưu mã khách đầu tiên của phiên.

```powershell
$png = Join-Path $env:LOCALAPPDATA ("Nha-Minh-QR-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".png")
.\NhaMinh-v2.1.exe --start --save-qr "$png"
```

Lệnh chỉ tạo **tệp PNG mới** tại thư mục có sẵn. Chọn **Chỉ máy này** hoặc **Microsoft riêng tư** thì không xuất ảnh. Nếu ứng dụng đang mở, lệnh chỉ hiện lại cửa sổ cũ. Ảnh đã lưu còn trên máy sau khi ngắt link, nhưng mã đã hết hiệu lực.

### Lấy mã nguồn

Nếu chưa có mã nguồn, mở PowerShell ở thư mục muốn lưu dự án và chạy hai lệnh sau để tải bản công khai.

```powershell
git clone https://github.com/maousekai/rag-thiet-bi.git
Set-Location -LiteralPath .\rag-thiet-bi
```

### Dựng lại EXE

Từ thư mục gốc của dự án, dùng Python 3.12 x64 và trình biên dịch `csc.exe` của .NET Framework 64 bit. Nếu đã có `.venv-app`, bỏ qua bước tạo môi trường. Trên máy không có lệnh `py`, có thể gọi trực tiếp Python 3.12 ở vị trí cài đặt.

```powershell
if (!(Test-Path -LiteralPath ".\.venv-app\Scripts\python.exe")) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        py -3.12 -m venv .venv-app
    } else {
        & "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv-app
    }
}
$python = ".\.venv-app\Scripts\python.exe"
& $python -m pip install -r requirements-app.txt "resvg-py==0.6.0"
& $python -m tools.build_windows --out .\work\NhaMinh-local.exe
```

Bản thử nằm trong `work`. [Công cụ dựng](../tools/build_windows.py) kiểm tra mã băm Python và pip, tạo biểu tượng, đóng gói dữ liệu và biên dịch cửa sổ WPF. Khi chuẩn bị phát hành, đóng ứng dụng rồi chạy hai lệnh sau. Lệnh đầu ghi lại `NhaMinh.exe` và `desktop/checksums.json` ở dự án. Lệnh sau đối chiếu cả EXE lẫn các tệp nguồn đã đóng gói.

```powershell
& $python -m tools.build_windows
& $python -c "from tools.build_windows import ROOT, verify_app; verify_app((ROOT / 'NhaMinh.exe').read_bytes())"
```

[Cách chuẩn bị ba tệp nhận ảnh](anh-v21.md#tái-tạo-và-cập-nhật) dùng cho bản phát hành. Đặt các tệp vào `work/scene` theo mã băm trong `tools/build_windows.py`, sau đó chạy lệnh dưới đây. Đặt bản có trọng số ngoài Git và ZIP nộp bài.

```powershell
& $python -m tools.build_windows --vision --out .\work\NhaMinh-v2.1.exe
```

### Kiểm thử

Để chạy đủ bộ, dùng Windows x64, Python 3.12 và [Node.js](https://nodejs.org/) trên PATH. Thiếu Node.js, pytest bỏ qua các ca mô phỏng giao diện và thời gian. Mở EXE để dùng hằng ngày không yêu cầu Node.js. Bài thử dựng cửa sổ với QR giả ở chế độ `--verify --layout` hoàn toàn ngoại tuyến.

```powershell
$python = ".\.venv-app\Scripts\python.exe"
& $python -m pip install -r requirements-test.txt
& $python -m pytest -q
& $python -m tools.check_web --port 7861
```

Lệnh cuối cần web LM Studio đang chạy. Thay cổng bằng `7860` nếu kiểm tra bản OCR. Dùng `& $python -m tools.check_model lmstudio` hoặc `& $python -m tools.check_model ollama` để kiểm tra riêng máy chủ mô hình. [Quy trình đánh giá](danh-gia.md) tách riêng phép đo đã khóa trên Kaggle.

### Chạy từ mã nguồn

Các tệp mở bằng dòng lệnh nằm trong [tools/cli](../tools/cli). Chúng cần Python 3.12 x64 hoặc uv và dùng môi trường `.venv-app`. Dùng **Ctrl+C** trong cửa sổ lệnh để dừng phiên chạy bằng cách này.

- `Mo_LM_Studio.cmd`, `Mo_So_Tay.cmd`, `Mo_Ollama.cmd` và `Mo_Qwen.cmd` mở các chế độ cục bộ tương ứng. `Cai_BGE.cmd` tải BGE-M3 và tạo chỉ mục.
- `Mo_Online.cmd` và `Dung_Online.cmd` dành cho Microsoft Dev Tunnels. Để cấp link khách, dùng **NhaMinh.exe**.
- LM Studio dùng cổng 1234 và Ollama dùng 11434. Nếu đổi cổng, đặt `RAG_PROVIDER_PORT` cùng giá trị cho tiến trình web và công cụ kiểm tra. Máy ít VRAM có thể đặt `$env:RAG_LM_GPU = "off"` trước khi nạp mô hình. Nếu có nhiều bản, chỉ rõ định danh cục bộ qua `RAG_MODEL` khi chạy bằng mã nguồn.
- Nếu LM Studio yêu cầu xác thực, cấp `LM_API_TOKEN` từ nơi lưu bí mật. Với `RAG_LLM=api`, cấu hình `RAG_API_URL` qua HTTPS cùng `RAG_MODEL` và `RAG_API_KEY` nếu cần. Câu hỏi và ảnh có thể được gửi tới nhà cung cấp. Xem chính sách dữ liệu trước khi dùng. Không đặt khóa trong URL.
