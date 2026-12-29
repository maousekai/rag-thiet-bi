# Ảnh dùng để học các chữ số hiển thị bằng bảy đoạn

Ba bộ dưới đây do người đăng cấp giấy phép cho dữ liệu ngay trên Kaggle. Kiểm tra trường `licenseName`, chủ sở hữu, phiên bản và mô tả qua API công khai ngày 28/12/2026, cùng các tệp đi kèm mỗi ZIP. Giữ ảnh và hộp nhãn ở máy phát triển.

| Mã | Nguồn và phiên bản | Người công bố | Giấy phép dữ liệu | Hình ảnh |
|---|---|---|---|---|
| `price` | [Seven segment display dataset YOLOv5, v1](https://www.kaggle.com/datasets/loclaurote/seven-segment-display-dataset-yolov5/versions/1) · [Thông tin nguồn](https://www.kaggle.com/api/v1/datasets/view/loclaurote/seven-segment-display-dataset-yolov5) | loïc lauréote, 2021 | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | Nhãn giá LCD, số tối, có nhiều cỡ số, chữ in và mã vạch hàng hóa. |
| `quad` | [7-Segment Display YOLOv8, v1](https://www.kaggle.com/datasets/cramatsu/7-segment-display-yolov8/versions/1) · [Thông tin nguồn](https://www.kaggle.com/api/v1/datasets/view/cramatsu/7-segment-display-yolov8) | cramatsu, 2024 | [MIT](https://opensource.org/license/mit) | Bảng LED bốn số, đoạn sáng trên nền tối, ảnh xám, có vạch tắt và góc chụp nghiêng. |
| `pump` | [7-segment-display-YOLOv11, v1](https://www.kaggle.com/datasets/rdtanx/7-segment-display-yolov11/versions/1) · [Thông tin nguồn](https://www.kaggle.com/api/v1/datasets/view/rdtanx/7-segment-display-yolov11) | Ridwan Maulana Tanjung, 2025 | [MIT](https://opensource.org/license/mit) cho bản phát hành Kaggle. Tệp `README.dataset.txt` và `data.yaml` trong ZIP ghi Public Domain cho [bản xuất Roboflow](https://universe.roboflow.com/ridwanexploration/7-segment-display-gxhnj-gldg5/dataset/1). | LCD hiển thị thể tích tại trụ bơm, có phản sáng, số tối trên nền sáng. |

Các ảnh mẫu đã xem là ảnh chụp màn hình thiết bị vật lý. Người tạo bộ dữ liệu đã tạo các biến thể từ ảnh chụp qua xoay, nghiêng, thay đổi độ sáng hoặc thêm nhiễu. Tên trước hậu tố xuất của Roboflow xác định một nhóm ảnh gốc. Nhiều tệp có thể cùng một lần chụp, một thiết bị có thể xuất hiện trong nhiều nhóm. Không có bằng chứng cho rằng mọi nhóm là các thiết bị độc lập.

## Chuẩn bị

Đặt ba ZIP theo thứ tự trên với tên `yolo.zip`, `segment8.zip`, `segment11.zip` trong `work/led-sources`. Có thể thêm `--download` để tải trực tiếp những ZIP còn thiếu từ Kaggle. Trình chuẩn bị kiểm tra giấy phép và phiên bản trước khi tải. Mã băm trong mã nguồn giúp phát hiện thay đổi tệp trước khi đọc nhãn.

- `source_id` là mã nhóm theo tên gốc trong ZIP, có tiền tố nguồn. Các tập `train`, `valid`, `test` được giữ theo nhà phát hành. Dừng nếu cùng ID gốc hoặc dữ liệu ảnh trùng SHA-256 xuất hiện ở hai tập khác nhau.
- `file` là đường dẫn JPEG tính từ thư mục chứa `digits.csv`. `id` là mã hộp, `label` là một chữ số gốc. Các tọa độ pixel `x1,y1,x2,y2` lấy cả mép trái và trên, loại mép phải và dưới. `polarity` mô tả độ sáng của nét số theo nguồn. `bright` là sáng trên nền tối, `dark` là tối trên nền sáng.
- Loại ảnh không có hộp, bản sao giống hệt, hộp rộng dưới 5 hoặc cao dưới 10 pixel, dấu thập phân và nhãn ghép `66`. Riêng bộ `quad` chỉ giữ các ảnh có đủ bốn hộp theo thứ tự ngang trùng tên tệp. Bỏ phần công tơ của bộ `pump` có thể kèm số hiệu thiết bị, chỉ giữ loạt có mã tên gốc gồm 40 ký tự hệ mười sáu.
- Chỉ huấn luyện từ `train`. `valid` dành cho tinh chỉnh. Để riêng `test` và các ảnh bảng điều khiển thiết bị gia dụng đánh giá độc lập.

## Giới hạn

Ba nguồn bổ sung chữ số từ 0 đến 9 và vị trí hộp. Chúng không có nhãn mã lỗi chữ cái hoặc tên hãng máy giặt, điều hòa. Các ảnh xuất sẵn có thể bị thiếu hộp, đọc nhầm và có biến thể gần trùng không phát hiện bằng SHA-256. Đã xem mẫu để kiểm tra nội dung, chưa xét tay mọi hộp. Phải đánh giá riêng trên bảng điều khiển thật trước khi kết luận hiệu quả nhận dạng mã lỗi.

## Đối chiếu tập đã lọc

| Nguồn | Nhóm ảnh gốc | JPEG sau lọc | Hộp train | Hộp valid | Hộp test |
|---|---:|---:|---:|---:|---:|
| Nhãn giá LCD | 688 | 1.656 | 7.860 | 756 | 336 |
| Bảng LED bốn số | 370 | 620 | 2.056 | 424 | 0 |
| Trụ bơm LCD | 849 | 2.073 | 7.713 | 632 | 380 |
| Tổng | 1.907 | 4.349 | 17.629 | 1.812 | 716 |

Tập huấn luyện gồm 3.802 tệp từ 1.360 nhóm ảnh gốc. Hai tập còn lại có lần lượt 390 và 157 nhóm. Tổng ba tập có 20.157 hộp. File CSV chuẩn hóa UTF-8 dùng xuống dòng LF có SHA-256 `53f0be37759dc5c351a3467d3d236dba7bb67371f4f13c8d0219ab60b9ab6bef`.

Bộ sưu tập trên loại các nguồn không có giấy phép rõ ràng hoặc có mâu thuẫn khi kiểm tra tệp gốc. Ví dụ, `7segdisp` có metadata Kaggle đặt Apache 2.0 nhưng tệp gốc `data.yaml` ghi Private. Bộ này bị loại khỏi ba nguồn sử dụng.
