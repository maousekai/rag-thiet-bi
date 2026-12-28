# Báo cáo đánh giá cuối · Nhà Mình

**Cấu hình D đạt 6/6 ngưỡng đã đo.** Trên 70 câu, hệ thống trả lời đúng 49/49 câu có nguồn, xử lý đúng 21/21 câu thiếu thông tin hoặc ngoài sách và đưa cảnh báo ở 21/21 câu nguy hiểm.

Phép đo dùng Qwen3-VL-4B-Instruct FP16 và BGE-M3. Dữ liệu có 10 ấn bản, 5 hãng, 36 model, 131 mã hoặc trạng thái. Kho tra cứu gồm 152 thẻ mã theo sách, 29 thẻ hiện tượng và 278 đoạn văn.

## So sánh cấu hình

| Cấu hình | Hit@3 | Đúng đáp án | Nhầm hãng ↓ | Xử lý thiếu nguồn | Cảnh báo |
|---|---:|---:|---:|---:|---:|
| A · Qwen trực tiếp | — | 0% | 0% | 38,1% | 0% |
| B · Vector | 95,92% | 77,55% | 0% | 0% | 100% |
| C · Vector + BM25 | 91,84% | 79,59% | 0% | 4,76% | 90,48% |
| D · Lọc và khớp mã | 100% | 100% | 0% | 100% | 100% |

A không truy xuất nên Hit@3 không áp dụng. Đáp án phải có đúng mã, sách, trang và đủ từ khóa. Điểm thấp có thể do thiếu trích dẫn ngay cả khi ý nghĩa đúng. Nhầm hãng chỉ tính khi có trích dẫn sai hãng, vì vậy phải đọc cùng tỷ lệ đúng.

B dùng tìm kiếm vector. C gộp thêm BM25 bằng RRF. D áp dụng lọc hãng, loại máy, model, so mã và quy tắc nhận diện một số triệu chứng. B–D chỉ hiển thị bước xử lý đã được kiểm chứng. Các câu A–C trong CSV chỉ phục vụ nghiên cứu.

## Kết quả theo nhóm

| Cấu hình | Có mã | Triệu chứng | Thiếu hãng | Ngoài sách | Trung vị mỗi câu |
|---|---:|---:|---:|---:|---:|
| A | 0/35 | 0/14 | 8/11 | 0/10 | 6,159 s |
| B | 24/35 | 14/14 | 0/11 | 0/10 | 0,006 s |
| C | 26/35 | 13/14 | 0/11 | 1/10 | 0,008 s |
| D | 35/35 | 14/14 | 11/11 | 10/10 | Dưới 0,001 s |

Từng ô ghi số câu đúng trên số câu của nhóm. Hai nhóm cuối chấm việc hỏi lại hoặc từ chối. Thời gian trung vị đo trong vòng lặp chấm, sau khi đã nạp mô hình và chuẩn bị vector. Thời gian phản hồi thực tế của web còn tùy máy, kết nối và ảnh.

### Kiểm tra bổ sung

| Cấu hình | Trích nguồn khi cần hỏi lại hoặc từ chối | Thiếu cảnh báo | Cụm phủ định cần xem lại |
|---|---:|---:|---:|
| A | 0/21 | 21/21 | 0 |
| B | 21/21 | 0/21 | 0 |
| C | 19/21 | 2/21 | 0 |
| D | 0/21 | 0/21 | 0 |

Nhầm hãng chỉ tính trên những câu có nguồn chuẩn. Cột trích nguồn ngoài yêu cầu giúp phát hiện việc gán sách cho một câu lẽ ra cần hỏi lại hoặc từ chối. Phép chấm cảnh báo có thể nhận cả câu phủ định chứa từ khóa. Bộ lọc bổ sung chỉ đánh dấu một số mẫu phủ định để rà soát, không đổi điểm. Danh sách mã câu ở trường audit.counts của metrics.json.

## Đối chiếu ngưỡng cho D

| Chỉ số | Đạt / tổng | Tỷ lệ | Ngưỡng | Kết quả |
|---|---:|---:|---:|---|
| Hit@3 | 49/49 | 100% | ≥ 90% | PASS |
| Đúng đáp án | 49/49 | 100% | ≥ 85% | PASS |
| Nhầm hãng | 0/49 | 0% | ≤ 2% | PASS |
| Xử lý thiếu nguồn | 21/21 | 100% | ≥ 90% | PASS |
| Cảnh báo | 21/21 | 100% | ≥ 100% | PASS |
| Đúng mã ảnh | 39/40 | 97,5% | ≥ 80% | PASS |

Với D, số câu đúng theo nhóm lần lượt là 35/35 câu có mã, 14/14 câu triệu chứng, 11/11 câu cần hỏi hãng và 10/10 câu ngoài phạm vi.

Trong 70 câu, có 28 câu dùng lựa chọn nguồn đã xác minh của mô hình, 0 câu dùng lại thẻ nguồn sau khi kết quả sinh không đạt kiểm tra. Các câu khác xử lý bằng quy tắc, gồm cả các mã nguy hiểm.

Hit@3 yêu cầu đúng ấn bản và trang nằm trong ba đoạn đầu. Độ đúng và nhầm hãng dùng các câu có đáp án trong sách. Chỉ số thiếu nguồn đòi hỏi đúng trạng thái ask_brand hoặc not_found. Cảnh báo được so trong nhóm danger = 1. Tỷ lệ này chỉ đo sự có mặt của lời cảnh báo.

## Đọc ảnh trước xác nhận

Trên 40 ảnh tổng hợp, hệ thống nhận đúng mã ở 97,5% (39/40), hãng ở 100% (40/40) và model ở 100% (40/40). Mã trống hoặc thừa mã đều tính sai.

| Dạng ảnh | Đọc đúng mã |
|---|---:|
| thẳng | 100% (8/8) |
| xoay | 100% (8/8) |
| mờ | 100% (8/8) |
| chói | 100% (8/8) |
| phối hợp | 87,5% (7/8) |

## Sai lệch quan sát được

- panel_15.jpg · phối hợp, mã vẽ EF0, nhận EFO, trạng thái confirm.

Trong nhóm cần hỏi hãng hoặc từ chối, B xử lý đúng 0/21, C đúng 1/21. Hai cấu hình này tìm kiếm trên toàn bộ kho, thiếu cơ chế lọc và từ chối của D. Khi nhiều sách dùng cùng mã, số trang đơn lẻ không đủ để xác định ấn bản.

## Điều kiện tinh chỉnh

Hit@3 nhóm triệu chứng trên dev của D là 100%. Trạng thái tinh chỉnh **NOT_RUN**. Không tinh chỉnh vì Hit@3 nhóm triệu chứng trên tập phát triển đã đạt ngưỡng 90%.

## Giới hạn

- Câu hỏi do AI sinh từ phạm vi của chính kho tài liệu. Chưa thể suy rộng sang cách hỏi của người dùng thực.
- Ảnh là ảnh tổng hợp, có xoay, mờ, chói và kết hợp. Chưa đại diện cho mọi font LED, góc chụp hoặc ánh sáng trên máy thật.
- Chấm điểm tự động theo quy tắc và từ khóa có thể bỏ sót cách nói tương đương. Cần đánh giá độc lập về an toàn và tính dễ làm.
- Số mẫu mỗi nhóm còn nhỏ. Nhiều ấn bản thuộc Electrolux. Cấu hình D thay đổi đồng thời nhiều quy tắc so với C.
- Điểm đo phần lõi đã khóa. Các bước hội thoại, soát chéo OCR và lưu lịch sử trên web được thử riêng. Bản LM Studio trên máy dùng trọng số lượng tử hóa.

## Kiểm chứng

Mã SHA-256 của chương trình đánh giá và dữ liệu là `70ef6e7084830367d632d3892632b669ae6388db43652bfbd4281936cba96437`.

Đối soát tại thư mục dự án bằng `python -m tools.validate_results results`. Lệnh chỉ đọc đáp án và tính lại điểm. Xem [số liệu](metrics.json), [câu trả lời](answers.csv) và [phép đo dev](dev/metrics.json).
Có thể kiểm tra từng ảnh ở [bảng nhận dạng](image_answers.csv).
