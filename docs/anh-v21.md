# Nhà Mình 2.1 · Gửi một ảnh khi chưa biết tên máy

## Dùng trên điện thoại hoặc máy tính

- Chọn **Nhận diện từ ảnh**. Chụp trọn mặt trước của một máy hoặc chọn ảnh có sẵn rồi nhấn gửi. Bạn có thể hỏi luôn “Đây là máy gì?”. Nếu thiết bị có mã lỗi, chụp thêm dãy ký tự đang sáng. Che số sê-ri, mã QR, thông tin cá nhân và khuôn mặt.
- Kiểm tra tên vừa nhận ra. Khi cần, chọn **Đổi thiết bị**. Trong **Chọn thiết bị**, chỉ cần chọn **Tên thiết bị**. Phần hãng, mã trên tem và tên riêng đều tùy chọn. Có thể hỏi tiếp “Mình không biết mã máy” hoặc nêu tình trạng.
- Chọn **+ → Tìm ảnh và hướng dẫn** để tìm theo tên, hãng hoặc mã. Có thể lọc theo kiểu cửa hoặc điều hòa. Ảnh và PDF tham khảo chỉ mở khi bấm liên kết. Nội dung bên ngoài có thể thay đổi hoặc yêu cầu Internet. Không gửi ảnh đang hỏi đến cửa hàng.
- Khi thấy mã chính xác trên tem, thử nhập `EWF1124D3EC`. Bản tiếng Việt có phần xử lý sự cố ở [trang 30](https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf1124d3ec/260112jqpr.pdf#page=30). Tên in trên tem và mã lỗi đang sáng là hai thông tin khác nhau. Trình xem PDF có thể bỏ qua số trang trong đường dẫn.
- Nhận diện ảnh chỉ gợi ý. Nhiều máy có cùng vỏ, khác công suất hoặc thị trường. Hai máy LG và năm máy Daikin trong dữ liệu quốc tế dùng chung ảnh theo nhóm. Khi ảnh thiếu chữ hoặc mờ, không tự chọn mã máy. Đối chiếu trực tiếp trước khi xác nhận mã lỗi.

## Danh mục ngày 29/12/2026

[Danh mục sản phẩm](../src/library/devices.json) có 463 mã khác nhau sau khi gộp theo mã đầy đủ. Có 219 máy giặt cửa trước, 120 máy giặt cửa trên và 124 điều hòa. Trong đó có cả máy giặt sấy tích hợp. Năm ghi trong nguồn gồm 55 mã năm 2025 và 41 mã năm 2026. Năm trống nghĩa là chưa đủ thông tin. Đây là một lần thu thập, chưa bao quát mọi thiết bị hoặc xác minh tồn kho.

| Nguồn trước khi gộp | Số mã | Cách kiểm tra |
| --- | ---: | --- |
| [Điện Máy Xanh](https://www.dienmayxanh.com/may-giat/may-giat-electrolux-inverter-11-kg-ewf1124d3ec) | 224 | Dùng trang công khai được lập chỉ mục vì máy chủ chặn truy cập tự động. 185 mã có thông số trực tiếp, 39 mã phân loại theo dòng. Đối chiếu thêm ảnh tại hãng và nhà bán lẻ khác. |
| Trang hãng tại Việt Nam | 208 | [Thế Giới Di Động](https://www.thegioididong.com/) chuyển mục máy giặt sang Điện Máy Xanh. Nhóm này dùng sản phẩm của [Electrolux](https://www.electrolux.vn/thiet-bi/may-giat/), [Samsung](https://www.samsung.com/vn/), [LG](https://www.lg.com/vn/) và [Daikin](https://www.daikin.com.vn/). |
| Nhà bán lẻ nước ngoài | 147 | 75 tại [Croma Ấn Độ](https://www.croma.com/daikin-convertible-1-5-ton-4-star-inverter-split-ac-with-dew-clean-technology-2026-model-copper-condenser-ftkp50xv16-/p/325715), 50 tại [COURTS Singapore](https://www.courts.com.sg/samsung-front-load-washer-7.5kg-ww75ta046te%2Fsp-IP165928.html), 16 tại [Appliances Direct Anh](https://www.appliancesdirect.co.uk/p/f4y513wwln1/lg-f4y513wwln1--freestanding-washing-machine) và 6 tại [COURTS Malaysia](https://www.courts.com.my/). |

407 mã có đường dẫn ảnh, 305 mã có liên kết hướng dẫn. Trong số này, 261 mã có PDF đã mở và kiểm tra mã băm, tổng cộng 161 tệp khác nhau theo SHA-256. Một tài liệu có thể dùng cho nhiều máy. 23 mã được đánh dấu dùng sách chung theo ký hiệu dòng LG. Đã đối chiếu ảnh trang đầu phần xử lý sự cố với văn bản cho 130 mã thuộc 80 tệp. 44 mã còn lại chỉ có đường dẫn Samsung công bố, chưa tải được từ máy chủ tài liệu. Các sách chưa khớp đã bị loại khỏi liên kết của máy liên quan.

Phần hỏi đáp từng bước vẫn dựa trên [29 ấn bản cho 93 mã máy](tai-lieu-mo-rong.md). Trong danh mục mới, 56 mã trùng hoặc tương ứng với mã Việt Nam đã có hướng dẫn. Các mã còn lại chỉ cung cấp thông tin và liên kết đã tìm được. Hướng dẫn cho một thị trường có thể khác phiên bản khác cùng dòng. Không gán hướng dẫn xử lý lỗi chỉ vì hai mã giống nhau.

## Lớp nhận diện thiết bị

Đã bổ sung [306 ảnh kèm ghi công và giấy phép từng tệp](devices-v21.csv), gồm 121 ảnh máy cửa trước, 68 ảnh máy cửa trên, 27 ảnh dàn lạnh, 7 ảnh điều khiển và 83 ảnh đối chứng. Có 304 ảnh Flickr và 2 ảnh Wikimedia Commons. 165 ảnh tìm qua [Open Images](https://storage.googleapis.com/openimages/web/download_v7.html) đã kiểm tra giấy phép riêng tại nguồn. 290 ảnh [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), 2 ảnh [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) và 14 ảnh [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Cột `source_url`, `title`, `attribution`, `copyright_notice` và `license_url` lưu nguồn, tác giả và điều kiện. Dữ liệu JPEG dùng tại chỗ đã bỏ siêu dữ liệu. Đặc trưng lấy trên ảnh thu nhỏ và bản lật ngang.

Đã loại ảnh trùng và gần trùng với tập phát triển trước, ảnh thử và bản lật. Ngưỡng khoảng cách Hamming trên mã băm cảm nhận 64 bit là 10. Ghép cùng [120 ảnh toàn cảnh](anh-huan-luyen.md) và [60 ảnh cận cảnh](anh-can-canh.md) được 486 ảnh trong 482 nhóm. Giữ cố định CLIP, huấn luyện lại lớp phân loại tám nhãn. Bỏ từng nhóm để kiểm tra trên tập phát triển cho kết quả 411/486. Chỉ số này dùng để kiểm tra huấn luyện. Không huấn luyện trên ảnh cửa hàng, ảnh người dùng, ảnh thử độc lập hay nội dung PDF.

## Đánh giá tách riêng

Cùng 75 ảnh Internet chưa dùng để phát triển, mỗi ảnh một lượt chat mới. Đầu vào không kèm tên tệp, hãng, mã hay nhãn. [Công cụ đo](../tools/check_photos.py) nén lại với cạnh dài tối đa 1.920 px, chất lượng JPEG 94, chế độ Cân bằng, `--backend none`. Đối chiếu mã băm từng ảnh đầu vào của hai phiên bản. Mã băm của bảng kiểm tra cục bộ là `04ecda3a9eafa7d49a3870c612ee046b29df3bbd3c72495796788fb18e39e485`.

| Nhóm, mỗi nhóm 15 ảnh | [2.0.0](https://github.com/maousekai/rag-thiet-bi/releases/tag/v2.0.0) | 2.1.0 |
| --- | ---: | ---: |
| Máy giặt cửa trước | 15 | 15 |
| Máy giặt cửa trên | 12 | 13 |
| Dàn lạnh treo tường | 8 | 9 |
| Điều khiển điều hòa | 15 | 15 |
| Loại đúng ảnh ngoài phạm vi | 8 | 8 |
| **Tổng đúng** | **58/75** | **60/75** |
| Không gợi ký hiệu từ ảnh toàn cảnh | 72/75 | 71/75 |

Bốn ảnh bị gợi ý ký hiệu ở bản mới. Cả 75 lượt đều chờ xác nhận hoặc cần thông tin thêm, không đưa bước tự sửa. Khác biệt hai ảnh đúng chưa đủ kết luận khả năng áp dụng trên thị trường. Hiện còn nhầm máy sấy với máy giặt, dàn lạnh với vật khác. Phép đo này không đánh giá độ chính xác đọc mã máy trên tem.

Thử riêng ảnh sản phẩm quốc tế bằng hàm phân loại hình ảnh. Trong 147 mã có 142 tệp khác nhau theo SHA-256. Sau khi lọc ảnh gần trùng theo từng cách xử lý, đúng 42/75 khi đọc RGB trực tiếp, đúng 42/68 khi ghép nền trắng và nén như ảnh gửi trên điện thoại. Hai nhóm ảnh sau lọc khác nhau. Ở cách thứ hai, đúng 26/33 cửa trước, 9/20 cửa trên, 7/15 điều hòa. Không gộp với 75 ảnh hội thoại. Ảnh nền trơn và máy cửa trên vẫn là điểm yếu.

## Tái tạo và cập nhật

Từ gốc kho, dùng môi trường Python 3.12 với [các gói nhận ảnh](../requirements-led.txt). Tệp gốc và trọng số nằm trong `work`. Chỉ dùng `--fetch` khi cần tải lại các ảnh đã duyệt. Kiểm tra giấy phép, SHA-256 và dừng khi dữ liệu nguồn thay đổi.

```powershell
python -m tools.download_scene
python -m tools.prepare_appliances --fetch
python -m tools.prepare_panels --fetch --whole-manifest docs/appliances.csv
python -m tools.prepare_devices --fetch
$env:OPENBLAS_NUM_THREADS = "1"
python -m tools.train_scene work/led-sources/appliances/appliances.csv work/train-device-v21 --supplement work/led-sources/panels-ho-tro/panels.csv --supplement work/led-sources/devices-v21/devices-v21.csv
python -m tools.update_products
```

Dùng `appliance.npz` vừa tạo thay cho đầu phân loại cũ khi làm theo [quy trình đóng gói](anh-v2.md#dựng-lại-bộ-nhận-ảnh). Hai tệp CLIP và LED giữ nguyên. Bản phát hành đã kiểm tra SHA-256 của cả ba tệp. Chênh lệch phần cứng hoặc thư viện có thể làm thay đổi byte khi huấn luyện lại.

[Trình nhập](../tools/update_products.py) nhận các bảng CSV UTF-8 đã rà soát với các cột `model,brand,scene,title,source_url,image_url,manual_url,year`. Có thể thêm `series,store_url,image_source,evidence_url`. Đặt nguồn hãng trước nguồn cửa hàng. Giữ cả hậu tố thị trường. Khi có cùng mã nhưng khác hãng hoặc loại, phải đối chiếu trước khi gộp. Từng PDF gốc đặt ngoài kho với tên là SHA-256 của URL UTF-8 kèm `.pdf`. Bảng trang là JSON ánh xạ SHA-256 nội dung sang số trang PDF bắt đầu từ 1, đã xem ảnh trang và văn bản. Dùng PyMuPDF khi đối chiếu tệp cục bộ.

```powershell
python -m tools.update_products work/v21/tgdd-checked.csv work/v21/dmx-checked.csv work/v21/intl-checked.csv --pdf work/v21/byurl --chapters work/v21/chapters/pages.json --out work/v21/candidate.json
python -m tools.update_products --pdf work/v21/byurl
```

Những đường dẫn trong `work/v21` là dữ liệu tại máy phát triển. Để cập nhật, rà soát bản mới rồi thay `src/library/devices.json`, kiểm tra lại các câu hỏi và đóng gói. Không tự tải tài liệu khi khách mở web. Tệp đính kèm gốc, lịch sử trò chuyện và thông tin phiên khách không đi vào kho.
