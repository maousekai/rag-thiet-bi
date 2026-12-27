# Cách đánh giá

## Tách phần đo khỏi phần chat

Bản khóa gồm các tệp dữ liệu và tám mô-đun lõi do `src.evaluate.fingerprint` liệt kê. Mã SHA-256 được chuẩn hóa kết thúc dòng và lưu ở [evaluation.lock](../evaluation.lock). Giao diện, quản lý hội thoại, lựa chọn mức xử lý và phần đối chiếu ảnh bổ sung là lớp ngoài. Điểm A–D không đo các tính năng đó. Kiểm thử hội thoại được ghi riêng.

- A dùng Qwen trực tiếp. A cần đoán đúng cả trang và trích dẫn theo cùng thước đo. Hit@3 không áp dụng cho A.
- B dùng vector BGE-M3 và Chroma. C bổ sung xếp hạng theo từ khóa BM25, gộp bằng RRF. D thêm lọc theo thiết bị, hãng, model, khớp mã và nhận diện một số triệu chứng. B–D kiểm chứng lựa chọn nguồn trước khi lấy câu trả lời đã soát. Không thể quy toàn bộ khác biệt giữa C và D cho một bước duy nhất.
- 100 câu do AI sinh, gồm 50 câu có mã, 20 câu hiện tượng, 15 câu thiếu hãng và 15 câu ngoài phạm vi. Dùng 30 câu dev để phát triển, 70 câu test để chấm cuối. 40 ảnh LED là ảnh tổng hợp. Ảnh mẫu ở `examples` tách khỏi 40 ảnh này. Không dùng dữ liệu người dùng thật.
- Tính độ đúng và nhầm hãng trên nhóm có đáp án trong sách. Độ đúng cần đúng sách, trang, mã, trích dẫn và đủ từ khóa chuẩn hóa. Nhầm hãng chỉ đo việc dùng sách sai hãng trong nhóm đó. Thiếu thông tin được chấm bằng đúng trạng thái hỏi hãng hoặc từ chối.
- Cảnh báo được so bằng cụm từ trong nhóm có nhãn nguy hiểm. Một câu phủ định cũng có thể chứa đúng từ khóa. Chỉ số này không thay đánh giá an toàn độc lập. Với ảnh, chấm mã đọc được trước khi người dùng sửa. Hãng và model được báo riêng.
- Chỉ cân nhắc tinh chỉnh trước khi khóa nếu Hit@3 của nhóm triệu chứng dev dưới 90%. Khi thất bại ở một ngưỡng, giữ kết quả của lần đo gốc.

## Kiểm thử trên máy cá nhân

Sau khi cài `requirements-test.txt`, chạy từ gốc kho với môi trường Python của ứng dụng.

```powershell
python -m pytest tests/test_gold.py -q
python -m pytest -q
python -m ruff check src tests tools
python -m src.evaluate --split dev --mode bm25 --backend none --variants D --out work/thu-dev
python -m tools.validate_results work/thu-dev
```

Ví dụ này chỉ thử quy trình bằng BM25. Chọn một thư mục trống ở lần chạy mới. Kết quả của LM Studio trên máy cá nhân, GGUF lượng tử hóa và Transformers FP16 có thể khác nhau.

## Kaggle riêng tư

Bản notebook đi cùng dự án thể hiện đúng lượt đã chuẩn bị. Dùng `tools/stage.py` để dựng lại gói từ danh sách cho phép. Khi nghiên cứu tiếp, tạo một thư mục thử riêng cho dev. Ví dụ lệnh dưới đây chỉ chuẩn bị tệp trên máy.

```powershell
python tools/stage.py ten_tai_khoan --split dev --dest work/thu-kaggle
```

Kiểm tra hai tệp metadata, chủ sở hữu và chế độ riêng tư trước khi gửi. Đầu vào là `payload.zip`, gồm mã nguồn chấm, dữ liệu đã xử lý và ảnh tổng hợp. Notebook kiểm tra mã băm, dùng PyTorch và CUDA được cấp, cài các gói đã ghim rồi gọi tiến trình Python mới. Đường dẫn đầu ra trên Kaggle là `/kaggle/working/rag-results` và tệp chứng cứ cùng cấp.

Với lượt cuối, notebook đo dev trước. Chỉ tiếp tục test khi bản khóa khớp và Hit@3 triệu chứng dev đạt ngưỡng. Khi bị dừng, giữ `run.json` và `checkpoint.jsonl` của chính lần đó để tiếp tục những câu còn thiếu. Không tải lại notebook đánh giá cuối như một cách thử chạy ứng dụng.

## Kiểm lại các số đã đo

Với thư mục kết quả hoàn chỉnh, chạy `python -m tools.validate_results results/dev` và `python -m tools.validate_results results`. Hai lệnh kiểm tra bản khóa, mã câu, tính duy nhất, trường dự đoán, số đếm và ngưỡng từ dữ liệu đã lưu. `python -m tools.report` và `python -m tools.dashboard` tái tạo báo cáo và trang HTML mà không gọi lại mô hình. Đầu ra của A–C chỉ để nghiên cứu, không dùng làm hướng dẫn sửa máy.
