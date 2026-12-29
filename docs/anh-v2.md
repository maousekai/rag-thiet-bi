# Nhà Mình v2 · Ảnh và hội thoại

**Ngày đo 29/12/2026 trên Windows.** Thử với LM Studio và Qwen3-VL-4B-Instruct Q4_K_M. Ảnh đi qua cùng hàm nhận tin nhắn mà web gọi. Các con số dưới đây đo riêng tính năng ứng dụng. [Kết quả gốc trên Kaggle](../results/report.md) giữ nguyên.

## Chụp và kiểm tra mã

1. Gửi ảnh cả máy khi chưa biết loại thiết bị. Ứng dụng có thể nhận ra máy giặt cửa trước, cửa trên, dàn lạnh treo tường hoặc điều khiển. Khi màn hình quá nhỏ, trợ lý gợi ý vị trí cần chụp gần. Không suy hãng, đời máy hoặc lỗi chỉ dựa trên kiểu cửa.
2. Nếu có mã, gửi ảnh rõ cả dãy. Trước khi gửi có thể nhấn **Khoanh mã** và kéo vùng chọn. Đừng cắt mất ký tự nhỏ, hàng dưới hoặc phần sau dấu gạch ngang.
3. Đối chiếu trực tiếp trên máy, nhất là O và 0, I và 1, S và 5. Kiểm tra lại hãng, tên máy và mã. Nếu kết quả mâu thuẫn, chọn lại hoặc gõ tay. Ảnh chỉ tạo gợi ý chờ xác nhận.

## So sánh trên ảnh để riêng

Cùng 44 tệp, cùng SHA-256 ảnh đầu vào của hai bản, không truyền tên ảnh, hãng hay đáp án. Mỗi ảnh tạo phiên hỏi mới bằng `Chat.turn`, mức **Cân bằng**. [Công cụ đo](../tools/check_photos.py) xoay theo EXIF, thu cạnh dài tối đa 1.920 px rồi nén JPEG chất lượng 94 để mô phỏng gửi từ điện thoại. Cách nén trong trình duyệt có thể khác. Không chụp lại màn hình hoặc đo tốc độ mạng điện thoại.

| Phép kiểm tra | [Bản trước](https://github.com/maousekai/rag-thiet-bi/commit/1e193dd8a566459028ed696e620fe3aed350a3bb) | v2 |
| --- | ---: | ---: |
| Nhận loại máy giặt và đúng kiểu cửa | Chưa có chức năng | 10/10 |
| Nhận điều hòa treo tường | Chưa có chức năng | 3/3 |
| Nhận ảnh ngoài phạm vi | Chưa có chức năng | 4/4 |
| Không gợi mã từ toàn cảnh khi không có mã | 17/17 | 17/17 |
| Đọc trọn mã ảnh thật | 10/20 | 14/20 |
| Không gợi mã trên ảnh âm tính của bộ cận cảnh | 4/4 | 3/4 |
| Đọc trọn mã trong ảnh ghép, tính riêng | 1/3 | 3/3 |
| Giữ kết quả ở bước chờ, chưa hướng dẫn từ ảnh | 44/44 | 44/44 |

Tính đúng khi danh sách mã trùng hoàn toàn với nhãn. Trong 6 ảnh thật đọc chưa đúng, 4 ảnh không trả mã và 2 ảnh sai ký tự hoặc thiếu chữ số. Một ảnh không có mã lại được gợi ý H0. Không tự động diễn giải phần đầu của mã có đuôi. Thời gian xử lý trung vị của 17 ảnh toàn cảnh giảm từ 5,28 xuống 0,68 giây. Với 27 ảnh còn lại, trung vị giảm từ 4,48 xuống 1,09 giây. Các số này phụ thuộc máy, trạng thái nạp mô hình và thứ tự chạy. Không tính thời gian hiển thị “Đang suy nghĩ”.

Tập này nhỏ, có 6 máy cửa trước và 4 máy cửa trên. Một ảnh từng trùng với bộ thử nghiệm huấn luyện ban đầu. Đã bỏ ảnh trùng khỏi dữ liệu phát triển, bỏ kết quả học thử và huấn luyện lại bộ phân loại cuối từ đầu. Các ảnh để riêng không dùng để chọn ngưỡng theo đáp án. Sau lần đo, một lỗi trên **ảnh mẫu của ứng dụng** đã được sửa để không cắt mất mã khi OCR đọc rõ cả model và mã trong cùng sách. Đã kiểm tra điều kiện mới trên toàn bộ ảnh đo và ảnh phát triển của hai bộ mã. Không ảnh nào đi qua nhánh mới.

Mã băm SHA-256 của danh sách đo, lưu ở máy kiểm tra do không phân phối lại ảnh gốc.

- Toàn cảnh · `31c045ec7cdc23efa16dd132696fbe2e8f22a89a420acbc65da1baf8e1af61b0`
- Cận cảnh · `095e5fe5090e76fc6db80eeaa88950a0f0fd61a88cf315e4fa675fb05a0aca87`

## Dữ liệu phát triển

- [22 ảnh trước đây](anh-thuc-te.md) gồm 18 ảnh có mã và 4 ảnh không mã. Bổ sung 16 ảnh có mã để phát triển. Ở mức Cân bằng, bản v2 đúng 34/34 mã và không gợi mã ở 4/4 ảnh còn lại. Nhanh đúng 33/34 mã. Soát kỹ trả đúng duy nhất 25/34 mã, đưa hai lựa chọn ở 8 ảnh và bỏ trống 1 ảnh. Không cộng các lựa chọn vào số đúng. Những ảnh này đã dùng để chỉnh thuật toán.
- [120 ảnh toàn cảnh](anh-huan-luyen.md) và [60 ảnh bổ sung](anh-can-canh.md) tạo 176 nhóm theo nguồn liên quan. Giữ cố định [CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/6b7c523703ae26e39be4b03774966f8571c7f523), huấn luyện lớp phân loại tám nhãn trên đặc trưng ảnh. Khi bỏ từng nhóm để dự đoán, lớp này đúng 150/180. Cách dùng trong ứng dụng gộp hai loại bảng điều khiển, có thêm so khớp đặc trưng mô tả. Đây là kiểm tra phát triển. Xem [giấy phép CLIP](../desktop/NOTICE-CLIP.txt) và [ghi công toàn cảnh](ghi-cong-anh.md), [ghi công cận cảnh](ghi-cong-can-canh.md).
- [Ba nguồn LED và LCD](du-lieu-led.md) có 4.349 tệp từ 1.907 nhóm. Lấy 8.460 vùng cắt từ phần huấn luyện gồm 3.802 tệp, kết hợp 39.540 mẫu sinh, tổng cộng 128.348 hộp ký tự. Dùng 47.000 mẫu huấn luyện và giữ 1.000 mẫu sinh để theo dõi. Mạng đọc ký tự có 138.509 tham số, học 12 vòng trên CPU. Giữ nguyên trọng số Qwen, CLIP và BGE.
- Trên tập kiểm tra riêng của các nguồn LCD, định vị được 680/716 chữ số và đọc đúng 569/716 trên 157 ảnh. Ảnh là nhãn giá và trụ bơm. Đơn vị đo là từng chữ số, không dùng tỷ lệ này để dự báo khả năng đọc cả mã lỗi máy giặt. Phần xác thực đạt 1.465/1.812 chữ số, trong đó 424/424 chữ số LED.

## Hội thoại và tài liệu

[Thư viện mở rộng](tai-lieu-mo-rong.md) thêm 19 sách và 57 model. Tổng cộng có 29 sách, 93 model, 597 dòng mã trong từng ấn bản, 153 cặp hãng và mã, 469 mục hướng dẫn. Các câu hỏi như “vì sao”, “đã làm rồi mà vẫn vậy” và “nhắc lại bước trước” dùng ngữ cảnh cuộc trò chuyện. Hỏi cách dùng trực tiếp trong chat. Có thể chuyển thiết bị bằng cách nói rõ hãng và model mới. Khi gặp nguy cơ, trợ lý ưu tiên dừng hướng dẫn.

- [46 kịch bản](dialogue-challenges.json) gồm 143 lượt, trong đó 100 lượt chấm đúng liên kết và số trang sách mới, 23 lượt chấm yêu cầu dừng. Bản mới đạt 99/100 và 23/23. Ca DC27.3 giữ cảnh báo sau khi người dùng đề cập cạy cửa, vì vậy thiếu trang mong đợi ở câu hỏi tiếp theo. Bản cũ dừng ở 12/23 lượt và chưa có các nguồn mới. Đây là kịch bản có chủ đích, chưa đo mức hài lòng của người dùng thực.
- Đối chiếu 1.995 câu mã theo model, 1.502 câu theo tiêu đề và 6.684 cách diễn đạt khác, đạt 10.181/10.181 trong phạm vi sinh từ danh mục. Có 92 model có mục mã và 76 model có mục hướng dẫn. Kiểm tra này đo sự nhất quán với thư viện.

```powershell
python -m tools.check_catalog --all-queries
python -m tools.check_dialogue
python -m pytest -q
python -m tools.import_evidence
```

## Dựng lại bộ nhận ảnh

Dùng Python 3.12 và môi trường riêng với [các gói huấn luyện](../requirements-led.txt). Xem các điều kiện sử dụng và nguồn dữ liệu ở trên trước khi tải. Chạy từ gốc dự án, với các thư mục đầu ra mới. Không cài PyTorch để dùng EXE.

```powershell
python -m tools.download_scene
python -m tools.prepare_appliances --fetch
python -m tools.prepare_panels --fetch --whole-manifest docs/appliances.csv
python -m tools.train_scene work/led-sources/appliances/appliances.csv work/train-device --supplement work/led-sources/panels-ho-tro/panels.csv
python -m tools.prepare_digits --download
python -m tools.led_samples work/train-mix --source work/led-sources/digits.csv --count 48000 --ratio .18 --seed 225731
python -m tools.train_led work/train-mix work/train-display --batch 96 --epochs 12 --threads 5 --device cpu --seed 312071
python -m tools.check_digits work/led-sources/digits.csv work/valid-digits.json --model work/train-display/led.onnx
```

Bản Windows sử dụng `work/scene/vision_model_quantized.onnx`, `appliance.npz` từ `train-device` và `led.onnx` từ `train-display` đặt tên `segments.onnx` trong cùng thư mục. Đối chiếu SHA-256 với [cấu hình dựng](../tools/build_windows.py) trước khi phát hành. Kết quả huấn luyện lại có thể khác byte trên phần cứng hoặc phiên bản thư viện khác. Giữ riêng đầu ra mới, kiểm chứng và lập bản kê mới nếu thay mô hình. Không bỏ qua kiểm tra mã băm.

Muốn đo ảnh mới, lập CSV gồm `id,file,sha256` với đường dẫn ảnh tương đối so với CSV. Giữ nhãn riêng. Khi LM Studio đã nạp mô hình, chạy `python -m tools.check_photos work/anh-moi/manifest.csv work/ket-qua-moi.jsonl`. Công cụ không ghi ảnh vào kết quả. Giữ kết quả ngoài Git vì có thể có nội dung nhận diện từ ảnh.
