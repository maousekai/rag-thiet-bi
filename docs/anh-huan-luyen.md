# Ảnh thật để nhận diện thiết bị

[Danh mục](appliances.csv) chốt ngày 28/12/2026 gồm 120 ảnh JPEG từ 85 tên tác giả. [Bảng ghi công](ghi-cong-anh.md) liên kết từng ảnh với trang nguồn, tác giả và giấy phép. Chỉ dùng các tệp trong `images/` được liệt kê tại cột `file`. Giữ ảnh ngoài kho mã và ngoài gói nộp.

| Nhãn | Số ảnh | Tiêu chí |
| --- | ---: | --- |
| `washer_front` | 36 | Máy giặt hoặc giặt sấy có cửa phía trước, có cả máy đặt trong hàng hoặc ghép bộ với máy sấy. |
| `washer_top` | 27 | Máy giặt nạp phía trên, nắp mở hoặc đóng, thấy thân máy hoặc cụm nắp và bảng điều khiển. |
| `ac_wall` | 31 | Dàn lạnh điều hòa treo tường trong phòng, nhiều góc và khoảng cách. |
| `ac_remote` | 10 | Điều khiển cầm tay của điều hòa, có cả loại đặt trên giá. |
| `other` | 16 | Đối chứng gồm dàn nóng, điều khiển thiết bị khác, tủ lạnh, lò vi sóng và máy rửa bát. |

## Cách dùng

Chạy ở thư mục gốc dự án với môi trường Python 3.12 đã kích hoạt. Đã kiểm tra với Pillow 12.3.0 và NumPy 2.3.5. Tải lại cần thêm Requests 2.34.2 và truststore 0.10.5.

[Trình kiểm tra ảnh toàn cảnh](../tools/prepare_appliances.py) đọc mặc định [docs/appliances.csv](appliances.csv). Mỗi đường dẫn trong cột `file` tính từ `work/led-sources/appliances/`. Khi kiểm tra ngoại tuyến, lệnh dưới đây chỉ đọc tệp đã có và báo lỗi nếu thiếu ảnh.

```powershell
python -m tools.prepare_appliances
```

Để lấy ảnh còn thiếu từ nguồn công khai, chạy lệnh sau rồi kiểm tra lại.

```powershell
python -m tools.prepare_appliances --fetch
python -m tools.prepare_appliances
```

Khi đủ ảnh, `--fetch` tạo bản sao đã kiểm chứng của danh mục tại `work/led-sources/appliances/appliances.csv` nếu chưa có. Dùng bản này khi công cụ huấn luyện cần tìm `images/` cạnh CSV. Tập lệnh giữ nguyên các tệp đã có và dừng nếu phát hiện sai mã băm, tệp thừa trong `images/` hoặc máy chủ từ chối. Nếu máy chủ yêu cầu chờ, làm theo hướng dẫn rồi chạy lại. Không tự ý thay thế ảnh đã bị gỡ hoặc có mã băm mới.

Có thể chỉ định lại danh mục bằng `--manifest` dưới `docs/` và thư mục ảnh riêng bằng `--root` dưới `work/led-sources/`. Công cụ kiểm tra nội dung danh mục theo SHA-256 và từ chối đường dẫn ra ngoài hoặc qua liên kết. Để đối chiếu thêm với 60 ảnh cận cảnh, xem [hướng dẫn ghép nhóm](anh-can-canh.md).

## Nguồn và xử lý

- 53 ảnh từ Wikimedia Commons. Đối chiếu siêu dữ liệu riêng của từng tệp qua MediaWiki với các trường Artist, Attribution, LicenseShortName, LicenseUrl và Restrictions. 67 ảnh từ Flickr được tìm qua Openverse và tìm kiếm công khai của Flickr. Đối chiếu trang từng ảnh Flickr qua ImageObject, định danh ảnh, tác giả, liên kết tệp và giấy phép hiện hành.
- Chỉ nhận CC BY hoặc CC0, có 74 ảnh CC BY 2.0, 2 ảnh CC BY 3.0, 22 ảnh CC BY 4.0 và 22 ảnh CC0. Ghi công theo [bảng riêng](ghi-cong-anh.md), giữ nguyên thông tin bản quyền khi sử dụng. Giấy phép áp dụng cho từng ảnh.
- Chọn nhãn bằng mắt. Loại ảnh thấy người, ảnh có thông tin cá nhân nhận diện được, các góc quá giống nhau, cận cảnh bộ phận không thể phân loại, ảnh vẽ và nguồn thiếu quyền rõ ràng. Không dùng ảnh Open Images validation hoặc ảnh người dùng để tạo danh mục này.
- Chỉ tải bản JPEG đã chọn của nguồn. Với Commons, đây thường là bản rộng 500 px do máy chủ tạo. Mã `download_sha256` nhận diện đúng bản tải, có thể khác mã của ảnh ở độ phân giải gốc. Cột `sha256` nhận diện bản dùng trong máy sau khi bỏ EXIF, GPS, chú thích và siêu dữ liệu phụ. Không cắt ảnh, không nén lại. Đã kiểm tra từng bản tải và đối chiếu dữ liệu điểm ảnh trước và sau xử lý.
- Từng tệp có trang nguồn, tên ảnh, tác giả, giấy phép, URL giấy phép, kích thước, mã băm và ngày đối chiếu. Cột `ref` là mã duyệt ảnh. Cột `flickr_id` có giá trị cho 79 ảnh, gồm 12 ảnh Commons có liên kết Flickr. Cột `copyright_notice` lưu thông báo bản quyền gắn trong JPEG nếu có.
- Dò trùng nội bộ theo liên kết, mã ảnh Flickr nếu có, SHA-256 và mã băm cảm nhận `phash` 64 bit. Đổi ảnh sang xám, thu về 32 × 32 bằng Lanczos, dùng khối 8 × 8 hệ số tần số thấp của biến đổi cosin rời rạc và so với trung vị. Khoảng cách Hamming nhỏ nhất trong tập là 12. Trình kiểm tra báo lỗi khi khoảng cách không quá 10.
- SHA-256 của `appliances.csv` UTF-8 với xuống dòng CRLF là `cdfe6208bd3688c0f338559ffad6447974b7ff694910858e1040846aa5e1a5f4`. Tập lệnh chấp nhận cùng nội dung dùng LF.

## Giới hạn

Đây là dữ liệu phát triển đã xem và chọn thủ công. Phép kiểm tra trùng ở đây chỉ xét nội bộ 120 ảnh. Sau khi đối chiếu riêng với nhóm kiểm thử, đã loại một ảnh máy giặt trùng nguồn và mã băm cảm nhận. Không sử dụng ảnh bị loại khi tái tạo. Không dùng tập này để kết luận độ chính xác ngoài thực tế. Nhóm điều khiển chỉ có 10 ảnh và 15 trong số 31 ảnh dàn lạnh do cùng một tác giả chụp. Có ảnh thương mại và tiệm giặt, không đại diện đầy đủ cho gia đình Việt Nam. Nhãn mô tả loại thiết bị, không xác minh hãng, model, mã lỗi hay tình trạng máy.
