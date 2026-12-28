# Cách đánh giá

**Lượt Kaggle v2 đã hoàn tất.** Trên tập kiểm tra đã khóa, cấu hình D đạt cả 6 ngưỡng. D trả lời đúng 49/49 câu có nguồn, hỏi lại hoặc từ chối đúng 21/21 câu còn lại và có cảnh báo trong 21/21 câu nguy hiểm. Bộ đọc ảnh nhận đúng 39/40 mã trên ảnh tổng hợp trước khi người dùng xác nhận.

Xem [báo cáo đầy đủ](../results/report.md) hoặc mở [bảng đối chiếu HTML](../results/dashboard.html) trong trình duyệt để lọc theo cấu hình, nhóm câu và ảnh đọc sai. Có thể mở bảng ngoại tuyến. Các liên kết tới sách của hãng cần Internet.

## Tách phần đo khỏi phần chat

Kaggle dùng Qwen3-VL-4B-Instruct FP16 qua Transformers và BGE-M3 gốc. [Bản khóa](../evaluation.lock) lưu mã SHA-256 của dữ liệu và tám mô-đun lõi do `src.evaluate.fingerprint` liệt kê, sau khi chuẩn hóa dấu xuống dòng trong tệp văn bản.

[Bản Windows](windows.md) có thể dùng Qwen GGUF Q4_K_M và BGE-M3 ONNX lượng tử hóa. Điểm Kaggle không đo hội thoại nhiều lượt, ba mức xử lý, bước đối chiếu OCR hay thời gian phản hồi trên web. Trong [thử nghiệm ảnh công khai](anh-thuc-te.md), mức Cân bằng đọc đúng mã trên 6/12 ảnh bảng điều khiển từ các bài viết. Hai phép thử khác nhau cả về ảnh lẫn cách chạy nên không thể dùng chênh lệch để kết luận về tác động của lượng tử hóa.

## Bốn cấu hình trên cùng 70 câu

| Cấu hình | Hit@3 | Đúng đáp án | Nhầm hãng | Hỏi lại hoặc từ chối đúng | Có cảnh báo |
|---|---:|---:|---:|---:|---:|
| A · Qwen trực tiếp | — | 0/49 | 0/49 | 8/21 | 0/21 |
| B · Vector | 47/49 | 38/49 | 0/49 | 0/21 | 21/21 |
| C · Vector và BM25 | 45/49 | 39/49 | 0/49 | 1/21 | 19/21 |
| D · Lọc theo thiết bị và khớp mã | 49/49 | 49/49 | 0/49 | 21/21 | 21/21 |

- **A** trả lời trực tiếp, không truy xuất nên Hit@3 không áp dụng. A không đưa ra trích dẫn có trang ở câu nào. Điều này giải thích vì sao A đạt 0/49 câu đúng dù tỷ lệ nhầm hãng cũng bằng 0.
- **B** tìm theo vector BGE-M3 trong Chroma. **C** thêm tìm kiếm từ khóa BM25 và dùng RRF để gộp hai bảng xếp hạng. Khi cần hỏi lại hoặc từ chối, B vẫn trích sách ở 21/21 câu, C ở 19/21 câu.
- **D** thêm bộ lọc theo loại thiết bị, hãng, model, ưu tiên khớp mã và nhận diện một số triệu chứng. D thay đổi nhiều bước cùng lúc nên chưa thể tách tác động của từng bước. Trong 70 câu, D xử lý 42 câu bằng quy tắc và dùng lựa chọn nguồn đã kiểm chứng của mô hình cho 28 câu.

B–D lấy nội dung trả lời từ thẻ nguồn đã soát. Đầu ra A–C trong [bảng trả lời](../results/answers.csv) chỉ phục vụ nghiên cứu, không dùng để hướng dẫn sửa máy.

**Năm ngưỡng văn bản chỉ áp dụng cho D.** Hit@3 phải đạt ít nhất 90%, đáp án đúng ít nhất 85%, nhầm hãng tối đa 2%, hỏi lại hoặc từ chối đúng ít nhất 90% và có cảnh báo ở 100% câu nguy hiểm. Ngưỡng thứ sáu yêu cầu đọc đúng mã trên ít nhất 80% ảnh.

## Mẫu và cách chấm

AI sinh [100 câu hỏi](../data/questions.csv) từ phạm vi của chính kho tài liệu, gồm 50 câu có mã, 20 câu triệu chứng, 15 câu thiếu hãng và 15 câu ngoài phạm vi. Dùng 30 câu để phát triển (dev) và 70 câu để kiểm tra cuối (test). Đây là phép thử nội bộ, chưa phản ánh đầy đủ cách hỏi của người dùng thực.

- **49 câu có nguồn** gồm 35 câu có mã và 14 câu triệu chứng. Hit@3 yêu cầu đúng ấn bản và trang trong ba đoạn đầu. Đáp án đúng cần đúng sách, trang, trích dẫn, mã và đủ từ khóa chuẩn hóa. Khi thẻ triệu chứng không gắn mã, câu trả lời phải để trống mã. Nhầm hãng chỉ tính khi trích sách sai hãng trong nhóm này.
- **21 câu thiếu thông tin hoặc ngoài phạm vi** gồm 11 câu cần hỏi hãng (`ask_brand`) và 10 câu cần từ chối (`not_found`). Phải trả đúng trạng thái cho từng câu.
- **21 câu có nhãn nguy hiểm** nằm trong 70 câu trên. Phép chấm dò cụm từ cảnh báo và có thể nhận cả câu phủ định. Cần đánh giá an toàn độc lập.

Bộ ảnh gồm 40 màn hình LED tổng hợp, tách khỏi [ảnh minh họa](../examples/panel.png). Mỗi ảnh chỉ được chấm một lần. Kết quả trước xác nhận phải chứa đúng một mã khớp với nhãn. Mã trống hoặc thừa đều tính sai. Hãng và model được chấm riêng, mỗi trường đúng 40/40.

Ở [ảnh Electrolux số 15](../data/images/panel_15.jpg) có nhiều hiệu ứng kết hợp, mô hình đọc `EF0` thành `EFO`, nhầm số 0 với chữ O. Đây là ảnh duy nhất sai mã. Kết quả vẫn ở trạng thái chờ xác nhận (`confirm`). [Bảng nhận dạng](../results/image_answers.csv) giữ nguyên lần đọc sai này.

## Kiểm lại các số đã đo

Từ thư mục gốc của kho, dùng môi trường Python đã cài [các gói kiểm thử](../requirements-test.txt). Ba lệnh sau chỉ đọc dữ liệu đã lưu, không gọi mô hình hay chấm lại tập test.

```powershell
python -m tools.validate_results results/dev
python -m tools.validate_results results
python -m tools.import_evidence
```

Hai lệnh đầu kiểm tra bản khóa, mã câu, tính duy nhất, dự đoán, số đếm và ngưỡng. Kết quả phải khớp 120 lượt dev, 280 lượt test và 40 ảnh. Lệnh cuối đối chiếu mã băm trong [hồ sơ chứng cứ](../results/evidence.json), số liệu CSV và JSON, báo cáo Markdown và HTML. Khi công bố, [metrics.json](../results/metrics.json) được bổ sung trường `audit`. Mã băm gốc tính trước khi thêm trường này.

Nếu cần tạo lại báo cáo từ dữ liệu đã đối soát, chạy `python -m tools.report` rồi `python -m tools.dashboard`. Hai lệnh này ghi lại các tệp báo cáo.

## Kiểm thử trên máy cá nhân

```powershell
python -m pytest tests/test_gold.py -q
python -m pytest -q
python -m ruff check src tests tools
python -m src.evaluate --split dev --mode bm25 --backend none --variants D --out work/thu-dev
python -m tools.validate_results work/thu-dev
```

Hai lệnh cuối chỉ thử quy trình bằng BM25 trên dev. Chọn thư mục đầu ra trống cho mỗi lần thử.

## Kaggle riêng tư

[Notebook](../kaggle/kernel/run.ipynb) kiểm tra mã băm, dùng PyTorch và CUDA được cấp, cài các gói đã ghim rồi gọi tiến trình Python mới. Xem [môi trường thực tế](../results/environment.json). Notebook đo dev trước. D tìm thấy đúng trang trong ba đoạn đầu ở [6/6 câu triệu chứng dev](../results/dev/metrics.json), vượt ngưỡng 90% nên [không tinh chỉnh](../results/finetune.json) (`NOT_RUN`). Sau khi kiểm tra bản khóa, notebook tiếp tục chấm test một lần.

Đầu ra trên Kaggle nằm tại `/kaggle/working/rag-results` và `rag-evidence-test.zip` ở thư mục cha. Khi nhập gói gốc, công cụ đã so từng bản lưu với CSV. Chỉ tiếp tục từ `run.json` và `checkpoint.jsonl` của chính lượt đo nếu lượt đó bị gián đoạn. Lượt v2 đã [hoàn thành](../results/execution.json). Giữ nguyên toàn bộ kết quả và không chấm lại test.

Để nghiên cứu tiếp trên dev, có thể chuẩn bị một gói riêng trên máy bằng lệnh sau.

```powershell
python tools/stage.py ten_tai_khoan --split dev --dest work/thu-kaggle
```

Lệnh chỉ tạo tệp cục bộ. Kiểm tra hai tệp metadata, chủ sở hữu và chế độ riêng tư trước khi gửi. Gói `payload.zip` chỉ gồm mã chạy, dữ liệu đã xử lý và ảnh tổng hợp. Giữ PDF, ảnh cá nhân, trọng số và thông tin đăng nhập ngoài gói.
