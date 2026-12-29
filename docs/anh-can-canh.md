# Ảnh phát triển để phân biệt bảng điều khiển và điều khiển cầm tay

[Danh mục](panels.csv) ngày 28/12/2026 gồm 60 ảnh JPEG, 51 tên tác giả. Mỗi ảnh có trang nguồn, tác giả, giấy phép và mô tả thay đổi trong [bảng ghi công](ghi-cong-can-canh.md). Toàn bộ 60 ảnh thuộc tập phát triển (`split=dev`). Chỉ đọc các tệp trong cột `file`. Giữ ảnh thật ngoài kho mã và gói nộp.

## Đọc nhãn

| Nhãn | Số ảnh | Phạm vi |
| --- | ---: | --- |
| `washer_panel` | 19 | Bảng nút, núm xoay, màn hình hoặc khu vực điều khiển của máy giặt, kể cả máy giặt công cộng. Không suy ra kiểu cửa từ ảnh cận cảnh. |
| `ac_panel` | 18 | 14 bộ điều khiển gắn cố định hoặc có dây, 1 bộ điều nhiệt, 2 màn hình trên dàn lạnh và 1 bảng núm trên thân máy. Nhóm này có cả thiết bị điều nhiệt của hệ thống sưởi và làm mát. |
| `ac_remote` | 4 | Điều khiển điều hòa cầm tay có màn hình. Ba ảnh riêng và một ảnh có nhiều điều khiển, trong đó điều khiển điều hòa ở tiền cảnh. |
| `appliance_label` | 3 | Một nhãn hướng dẫn, một nhãn năng lượng và một tem thông số thiết bị. |
| `other` | 16 | Bảng máy sấy, máy rửa bát, tủ lạnh, lò nướng, thiết bị bếp, máy lọc không khí, điều khiển TV, điều khiển sưởi và bảng trên ô tô. |

Cột `subtype` ghi chi tiết góc chụp hoặc thiết bị. Giá trị `wired` bao gồm các bảng gắn tường, kể cả khi không nhìn thấy dây. Hai ảnh `heating_control` ở nhóm `other` hiển thị chế độ sưởi hoặc bộ điều khiển sưởi. Ranh giới giữa bộ điều nhiệt đa năng và điều khiển sưởi có thể khó nhận ra qua hình dáng. Khi chỉ cần phân biệt điều khiển điều hòa cầm tay, hãy dùng `ac_remote` làm nhóm dương.

## Ghép với 120 ảnh toàn cảnh

Dùng `related_appliance_ref` nếu có, nếu trống thì dùng `ref`. Với [danh mục toàn cảnh](appliances.csv), dùng `ref`. Đặt các ảnh chung mã nhóm vào cùng một phần dữ liệu khi chia tập phát triển. Bốn cặp đã đánh dấu có góc chụp hoặc trạng thái khác nhau.

| Mã trong panels.csv | Mã trong appliances.csv | Lý do ghép nhóm |
| --- | --- | --- |
| `F1-31` | `F1-30` | Màn hình và toàn cảnh máy giặt Samsung tại cùng khu trưng bày. |
| `F1-60` | `M1-167` | Bàn phím và toàn cảnh máy giặt Sanyo. |
| `F2-39` | `F2-43` | Màn hình và dàn lạnh trong cùng loạt ảnh lắp điều hòa MRCOOL. |
| `M1-109` | `M1-110` | Điều khiển Panasonic mở nắp và đóng nắp. |

Ô trống chỉ cho biết chưa nhận ra ảnh liên quan trong nhóm 120. Các ảnh cùng tác giả hoặc địa điểm vẫn có thể liên quan. Nếu thử khả năng khái quát theo tác giả, cần ghép thêm theo `attribution`.

## Kiểm tra và tái tạo

Chạy từ thư mục gốc dự án với môi trường Python đã kích hoạt. Đã kiểm tra bằng Python 3.12.10, Pillow 12.3.0 và NumPy 2.3.5. Tải lại cần thêm Requests 2.34.2 và truststore 0.10.5.

[Trình kiểm tra ảnh cận cảnh](../tools/prepare_panels.py) dùng chung [phần xử lý ảnh](../tools/prepare_appliances.py) và đọc mặc định [docs/panels.csv](panels.csv). Cột `file` tính từ `work/led-sources/panels-ho-tro/`. Hai lệnh dưới đây chỉ đọc tệp có sẵn. Lệnh thứ hai đối chiếu thêm bốn mã tham chiếu và phát hiện trùng với [docs/appliances.csv](appliances.csv) mà không cần tải 120 ảnh toàn cảnh.

```powershell
python -m tools.prepare_panels
python -m tools.prepare_panels --whole-manifest
```

Để tải tệp còn thiếu từ nguồn công khai, sau đó kiểm tra cả hai danh mục, dùng các lệnh sau.

```powershell
python -m tools.prepare_panels --fetch
python -m tools.prepare_panels --whole-manifest docs/appliances.csv
```

Sau khi xử lý trong bộ nhớ và kiểm tra mã băm, tập lệnh ghi JPEG vào `images/`. Khi đủ ảnh, `--fetch` tạo bản sao đã kiểm chứng của danh mục tại `work/led-sources/panels-ho-tro/panels.csv` nếu chưa có. Dùng bản này khi công cụ huấn luyện cần tìm `images/` cạnh CSV.

Có thể chỉ định lại danh mục bằng `--manifest` dưới `docs/` và thư mục ảnh riêng bằng `--root` dưới `work/led-sources/`. Tập lệnh từ chối đường dẫn ra ngoài hoặc qua liên kết. Tập lệnh giữ nguyên tệp đã có và dừng khi phát hiện tệp thừa trong `images/`, sai mã băm hoặc máy chủ từ chối. Nếu máy chủ yêu cầu đợi, hãy chờ theo hướng dẫn rồi chạy lại. Ảnh bị gỡ hoặc được máy chủ tạo lại với mã băm khác cần xác minh riêng. Ba ảnh cắt được nén lại nên cần cùng phiên bản thư viện JPEG để khớp từng byte.

## Nguồn và xử lý

- Có 19 ảnh Wikimedia Commons, đối chiếu từng tệp qua MediaWiki với tên tác giả, ghi công, giấy phép, liên kết giấy phép và hạn chế của nguồn. Có 41 ảnh Flickr, đối chiếu từng trang qua dữ liệu `ImageObject`, mã ảnh, tác giả, liên kết bản tải và giấy phép. Cột `flickr_id` có giá trị ở 47 dòng, gồm 6 ảnh Commons ghi nguồn Flickr.
- Có 43 ảnh CC BY 2.0, 8 ảnh CC BY 4.0 và 9 ảnh CC0. Giữ tên tác giả, tên ảnh, liên kết trang nguồn, liên kết giấy phép và thông báo bản quyền đi kèm trong [bảng ghi công](ghi-cong-can-canh.md). Mỗi giấy phép áp dụng cho ảnh tương ứng.
- Chọn ảnh và nhãn bằng mắt. Loại khỏi phần ảnh sử dụng những vùng có người, thông tin cá nhân hoặc số sê-ri cá biệt nhận ra được. Không dùng ảnh người dùng hay bộ Open Images validation để lập danh mục.
- `download_sha256` nhận diện đúng phiên bản JPEG ở `download_url`, có thể là bản thu nhỏ. `sha256`, `width`, `height` và `phash` mô tả ảnh sau xử lý. Trình tái tạo kiểm tra điểm ảnh trước và sau khi lọc EXIF, GPS, chú thích và siêu dữ liệu phụ. Có 57 ảnh giữ nguyên khung và điểm ảnh của bản tải.
- Cột `crop_xyxy` của ba ảnh còn lại ghi tọa độ trái, trên, phải, dưới tính bằng pixel từ góc trên bên trái của bản tải. Không lấy hàng dưới và cột phải. Cắt `M2-4` để giữ điều khiển điều hòa, `F8-105` để giữ bảng máy giặt và `F10-37` để loại bảng giá. Ba khung được lưu lại dưới dạng JPEG RGB, chất lượng 96, lấy mẫu màu 4:4:4.
- SHA-256 của `panels.csv` UTF-8 dùng CRLF là `5c7d3bc8f268a1049b7a0263981ac15f5c0c70d4ccdc0040135b62ed3b18263e`. Danh mục 120 ảnh dùng để so có SHA-256 `cdfe6208bd3688c0f338559ffad6447974b7ff694910858e1040846aa5e1a5f4`. Trình kiểm tra chấp nhận nội dung tương đương với LF.

## Kết quả và giới hạn

Đã tái tạo đủ 60 ảnh từ 60 bản tải và đối chiếu từng byte. Đã thử tải lại trực tiếp hai ảnh cắt `M2-4` và `F8-105` từ hai nguồn. Cả hai đều khớp. Trình kiểm tra cũng từ chối các bản thử bị cắt mất byte cuối ở cả 60 bản tải và 60 ảnh đã xử lý.

Đã so đường dẫn nguồn, đường dẫn bản tải, mã Flickr nếu có, SHA-256 và mã băm cảm nhận 64 bit. Ảnh xám thu về 32 × 32 bằng Lanczos, lấy khối 8 × 8 hệ số tần số thấp của biến đổi cosin rời rạc rồi so với trung vị. Trình kiểm tra báo lỗi khi khoảng cách Hamming không quá 10. Khoảng cách nhỏ nhất là 18 trong nhóm 60 và 16 khi so với 120 ảnh toàn cảnh. Nhóm kiểm thử đã đối chiếu riêng với 44 ảnh khóa và không phát hiện ảnh trùng. Các phép so này không loại trừ mọi trường hợp cùng máy hay cùng địa điểm.

Nhóm điều khiển cầm tay chỉ có bốn ảnh và nhóm tem chỉ có ba ảnh. Đây là dữ liệu phát triển đã chọn thủ công. Không dùng để ước lượng độ chính xác độc lập. Nhãn chỉ mô tả cảnh và loại thiết bị, không xác nhận model, nội dung OCR, mã lỗi hoặc tình trạng máy.
