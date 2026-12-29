# Đọc mã trên ảnh công khai · bản trước

Xem [kết quả v2 trên ảnh để riêng](anh-v2.md). Bộ 22 ảnh dưới đây được dùng để phát triển v2.

**Sau khi sửa, Cân bằng đọc đúng 11/18 ảnh có mã, Soát kỹ đúng 8/18 và Nhanh đúng 4/18.** Trên riêng 12 ảnh bảng điều khiển từ bài viết, kết quả vẫn là 6/12, 4/12 và 2/12 theo cùng thứ tự. Các mã đọc đúng thêm đều nằm ở hình minh họa hoặc ảnh ghép.

Hai lần thử dùng cùng 22 tệp từ Internet trên ứng dụng Windows. Đây là phép kiểm tra riêng, tách khỏi [lượt Kaggle với 40 ảnh tổng hợp](danh-gia.md). Bộ ảnh nhỏ và đã được dùng để tìm lỗi. Kết quả cho biết các trường hợp đã xem thay đổi thế nào, chưa cho biết tỷ lệ đọc đúng trên ảnh mới của người dùng.

## Sau khi sửa · 28/12/2026

Đã đối chiếu SHA-256 của 22 tệp với bản ghi ngày 27/12 rồi gửi lại từng tệp gốc ở ba mức xử lý qua máy chủ cục bộ. Cả 66 lượt dùng LM Studio và BGE-M3 Q8 kết hợp BM25. Mỗi lượt mở phiên riêng, chỉ gửi ảnh và mức xử lý ở bước đọc đầu tiên. Phép thử qua HTTP này kiểm tra phản hồi của máy chủ, chưa đo cách camera hay trình duyệt điện thoại chụp và nén ảnh.

| Nhóm và tiêu chí | Nhanh · OCR | Cân bằng · AI | Soát kỹ · AI đối chiếu OCR |
|---|---:|---:|---:|
| 12 ảnh bảng điều khiển từ bài viết (P1–P12) | 2/12 | 6/12 | 4/12 |
| 4 hình minh họa của hãng (G1–G3, S1) | 2/4 | 4/4 | 4/4 |
| 2 ảnh ghép điều khiển Daikin (C1–C2) | 0/2 | 1/2 | 0/2 |
| **Đọc đúng mã trên 18 ảnh có mã** | 4/18 | 11/18 | 8/18 |
| **Yêu cầu chụp lại trên 4 ảnh không mã** | 4/4 | 4/4 | 4/4 |

Điểm tính trước xác nhận. Ảnh có mã phải trả đúng một mã khớp nhãn, giữ cả số 0 đầu. Ảnh không mã phải trả danh sách trống và yêu cầu chụp lại. Khi đối chiếu từng ảnh ở cùng mức xử lý, có 7 lượt chuyển từ sai sang đúng, gồm 5 lượt đọc mã và 2 lượt nhận ra ảnh không có mã. Không có lượt nào chuyển từ đúng sang sai theo hai tiêu chí này.

### Những trường hợp thay đổi

- Với **G2 và G3**, máy chủ ghép ảnh PNG trong suốt lên nền trắng. Trên chính hai PNG gốc, Cân bằng và Soát kỹ đã đọc đúng `UE` và `DE` rồi hỏi hãng. OCR vẫn chưa đọc được. Hai bản JPEG thử riêng ngày 27/12 không tính vào kết quả này.
- Ở **C1**, Cân bằng đọc đúng `L5`, Soát kỹ yêu cầu chụp lại. Lần đầu cả hai trả `15, 000`. Ở **C2**, cả hai vẫn trả sai `E01, E02` cho màn hình `00`, nhưng đã bỏ hãng tự điền và hỏi lại. Hai lượt này dừng trước xác nhận.
- Ở **P3**, Cân bằng vẫn đọc đúng `E40`, lần này hỏi hãng và để trống model. Lần đầu ứng dụng tự điền Samsung và `EWF9000` cho ảnh Electrolux. Soát kỹ vẫn dừng vì OCR trả thêm `O18`. Ở **P9**, Soát kỹ cũng dừng vì AI đọc `5C` còn OCR đọc `I3`.
- Ở **P6**, Soát kỹ yêu cầu chụp lại và bỏ danh sách mã `18, 6E`. Ở **P12**, cả hai mức AI đều yêu cầu chụp lại thay vì đề nghị mã `11`. Cả hai ảnh vẫn bị tính sai vì chưa đọc được `DE` và `H11`.
- Ở **N1–N4**, hai mức AI để trống cả hãng và model trên bốn ảnh không mã. Đặc biệt, cả hai đều yêu cầu chụp lại N4 và không còn đề nghị xác nhận nhiệt độ 27 °C như một mã lỗi.

Trong 8 mã đúng ở mức Soát kỹ, AI và OCR cho kết quả trùng nhau ở 4 mẫu P4, P10, G1 và S1. Bốn mẫu còn lại chưa được OCR xác nhận. Cần đối chiếu trực tiếp mã trên màn hình và tem thiết bị trước khi xác nhận.

### Sau 23 lượt xác nhận

Cả 66 lượt đọc đều ở trạng thái chờ (`pending`), chưa hiển thị nguồn hoặc cho chuyển bước. Chỉ gửi xác nhận khi mã khớp nhãn, ứng dụng cho phép hỏi hãng hoặc xác nhận, hãng đã nhận khớp hoặc còn trống và model còn trống. Bước này dùng hãng của bài đăng. Một ảnh có thể được xác nhận ở nhiều mức xử lý.

| Kết quả sau xác nhận | Nhanh | Cân bằng | Soát kỹ | Tổng |
|---|---:|---:|---:|---:|
| Có trang sách | 3 | 10 | 7 | 20 |
| Không tìm thấy nguồn | 1 | 1 | 1 | 3 |
| **Đã xác nhận** | **4** | **11** | **8** | **23** |

Cả 20 lượt có nguồn đều khớp trang trong [danh mục nguồn](../data/sources.csv).

- Samsung có 8 lượt `4C` hoặc `5C` ở trang 47 và 3 lượt `DC` ở trang 48.
- Electrolux có 1 lượt `E40` ở trang 25.
- LG có 3 lượt `LE` và 2 lượt `UE` ở trang 32, cùng 2 lượt `DE` ở trang 31.
- Daikin có 1 lượt `L5` ở trang 73.

Ba lượt LG `LE` và một lượt Daikin `L5` đều có cảnh báo, yêu cầu gọi thợ và không cho chuyển bước. Ba lượt không có nguồn đều đến từ S1. Ứng dụng đọc đúng Samsung `5E` nhưng trả `not_found`, không tự đổi sang `5C`.

So với 17 lượt xác nhận ban đầu, có thêm 6 lượt. Bốn lượt đến từ G2 và G3, một từ C1 và một từ P3. Riêng P3 đã đúng mã từ lần đầu nhưng khi đó hãng và model không đủ căn cứ để xác nhận.

## Lần chạy đầu · 27/12/2026

Ngày 27/12/2026, ứng dụng chạy trên Windows với LM Studio, Qwen3-VL-4B và BGE-M3 Q8 kết hợp BM25. Đây là kết quả lần chạy đầu qua HTTP, giữ nguyên để đối chiếu khi ứng dụng thay đổi. Thử nghiệm tách khỏi [bộ đánh giá đã khóa](danh-gia.md) và 40 ảnh tổng hợp.

**Trên 12 ảnh bảng điều khiển từ các bài viết, Cân bằng đọc đúng trọn mã 6 lần, Soát kỹ 4 lần và Nhanh 2 lần.** Có một lần đọc đúng mã nhưng đoán sai cả hãng lẫn model. Cả hai chế độ dùng AI nhận nhầm nhiệt độ 27 °C thành mã. Cần kiểm tra lại trực tiếp trên máy trước khi xác nhận.

### Kết quả trên 22 ảnh gốc

| Nhóm và tiêu chí | Nhanh · OCR | Cân bằng · AI | Soát kỹ · AI đối chiếu OCR |
|---|---:|---:|---:|
| 12 ảnh bảng điều khiển hoặc điều khiển cầm tay từ bài viết | 2/12 | 6/12 | 4/12 |
| 4 hình minh họa từ LG và Samsung | 2/4 | 2/4 | 2/4 |
| 2 ảnh ghép điều khiển Daikin từ trang điện máy | 0/2 | 0/2 | 0/2 |
| **Đọc đúng mã trên 18 ảnh có mã** | 4/18 | 8/18 | 6/18 |
| **Yêu cầu chụp lại trên 4 ảnh không mã** | 4/4 | 3/4 | 3/4 |

Mỗi ảnh chạy một lần mỗi mức trong phiên riêng. Lượt đọc chỉ gửi nội dung tệp và mức xử lý qua `tools.check_web.LocalWeb.send(action="photo", image=…, effort=…)`, không đính kèm tên tệp, lời gợi ý, hãng, model hay mã. Dữ liệu đến máy chủ cục bộ ở cổng 7861. Đã xem ảnh và ghi nhãn trước khi chạy từng nhóm. Nhãn căn cứ vào ký tự sáng và cách hãng gọi mã trong trường hợp khó phân biệt. Ảnh lấy từ trang điện máy, trang sửa chữa và trang hỗ trợ hãng. Không thể xác thực độc lập lịch sử chỉnh sửa hoặc đời máy của từng ảnh.

Chỉ tính đúng khi `reading.codes` trước xác nhận chứa đúng một mã khớp nhãn đã viết hoa, kể cả số 0 đầu. Mã thừa, yêu cầu chụp lại hay bất đồng đều không được điểm khi có mã. Với đối chứng không mã, ứng dụng phải yêu cầu chụp lại và trả danh sách trống. Không cộng điểm nhờ sửa tay hay bỏ qua mã thừa. Dấu ✓ chỉ trường hợp AI và OCR trả cùng danh sách mã (`photo_checked`). Các mã Soát kỹ không có dấu ✓ chưa được OCR xác nhận.

### Kết quả từng ảnh

Bấm số mẫu để xem bài gốc. Màu đèn, góc chụp và chữ ngoài màn hình là đặc điểm quan sát, chưa đủ để kết luận nguyên nhân lỗi đọc.

| Mẫu | Nhãn trước khi chạy | Nhanh | Cân bằng | Soát kỹ | Đặc điểm |
|---|---|---|---|---|---|
| [P1](https://dienlanhbachkhoa.net.vn/loi-4c-tren-may-giat-samsung-nguyen-nhan-va-cach-khac-phuc/) | Samsung `4C` | Chụp lại | `4C` | `4C` | Mã xanh, bảng chụp gần |
| [P2](https://dienlanhbachkhoa.net.vn/loi-ie-may-giat-lg-nguyen-nhan-va-cach-khac-phuc/) | LG `IE` | `1E` | Chụp lại | Chụp lại | Đèn trắng lóa cạnh mã xanh lá |
| [P3](https://dienlanhbachkhoa.net.vn/loi-e40-may-giat-electrolux-nguyen-nhan-va-cach-khac-phuc-hieu-qua/) | Electrolux `E40` | `E40, O18` | `E40` | Bất đồng | Số nhỏ màu vàng, ảnh mờ |
| [P4](https://dienlanhsapa.com/kinh-nghiem/bao-tri-va-ve-sinh/khac-phuc-loi-dc-may-giat-samsung.html) | Samsung `DC` | `DC` | `DC` | `DC` ✓ | Chụp từ trên, tay che một phần phím |
| [P5](https://dienmaycholon.com/kinh-nghiem-mua-sam/loi-le-may-giat-lg-la-gi-nguyen-nhan-va-cach-khac-phuc-hieu-qua) | LG `LE` | Chụp lại | Chụp lại | Chụp lại | Nền tối, đèn trắng lóa |
| [P6](https://dienmaycholon.com/kinh-nghiem-mua-sam/huong-dan-cach-khac-phuc-loi-de-may-giat-lg-sieu-don-gian) | LG `DE` | Chụp lại | Chụp lại | `18, 6E` | Góc nghiêng, thấy cả vạch tắt |
| [P7](https://dienmayhongphuc.com/loi-oe-o-may-giat-lg/) | LG `OE` | Chụp lại | Chụp lại | Chụp lại | LED trắng, có phản quang |
| [P8](https://dienmaycholon.com/kinh-nghiem-mua-sam/loi-cl-may-giat-lg-la-gi-nguyen-nhan-va-cach-khac-phuc-loi-hieu-qua) | LG `CL` | Chụp lại | Chụp lại | Chụp lại | Bảng tiếng Bồ Đào Nha, tay chạm phím |
| [P9](https://dienmayhongphuc.com/may-giat-samsung-bao-loi-5c/) | Samsung `5C` | `I3` | `5C` | Bất đồng | Bảng rộng, ánh sáng gắt, chữ đỏ ngoài màn hình |
| [P10](https://dienmaycholon.com/kinh-nghiem-mua-sam/nguyen-nhan-va-cach-khac-phuc-hieu-qua-loi-5c-may-giat-samsung) | Samsung `5C` | `5C` | `5C` | `5C` ✓ | Chụp xiên, mã xanh nhạt |
| [P11](https://dienmaycholon.com/kinh-nghiem-mua-sam/nguyen-nhan-va-cach-khac-phuc-loi-4c-tren-may-giat-samsung) | Samsung `4C` | Chụp lại | `4C` | `4C` | Có tên hãng, nhãn Việt và Anh |
| [P12](https://dienmaycholon.com/kinh-nghiem-mua-sam/cach-khac-phuc-loi-h11-dieu-hoa-panasonic) | Panasonic `H11` | Chụp lại | `11` | `11` | Điều khiển có 11 ở trên và H mờ phía dưới |
| [G1](https://www.lg.com/us/support/help-library/lg-frontload-washer-why-is-an-le-error-code-displayed-on-my-washing-machine--20152890351149) | LG `LE` | `LE` | `LE` | `LE` ✓ | Sơ đồ phóng to ô hiển thị |
| [G2](https://www.lg.com/us/support/help-library/lg-washer-error-code-list--20150140270078) | LG `UE` | Chụp lại | Chụp lại | Chụp lại | Biểu tượng nền trong suốt |
| [G3](https://www.lg.com/us/support/help-library/lg-washer-error-code-list--20150140270078) | LG `DE` | Chụp lại | Chụp lại | Chụp lại | Biểu tượng nền trong suốt |
| [S1](https://www.samsung.com/us/support/troubleshoot/TSG10000997/) | Samsung `5E` | `5E` | `5E` | `5E` ✓ | Bảng nghiêng minh họa của hãng |
| [C1](https://dienmaycholon.com/kinh-nghiem-mua-sam/loi-l5-dieu-hoa-daikin-nguyen-nhan-va-cach-khac-phuc-hieu-qua) | Daikin `L5` | Chụp lại | `15, 000` | `15, 000` | Điều khiển có vết trầy và giờ 0:00 |
| [C2](https://dienmaycholon.com/kinh-nghiem-mua-sam/cach-khac-phuc-loi-00-dieu-hoa-daikin-nhanh-chong) | Daikin `00` | Chụp lại | `E01, E02` | `E01, E02` | Điều khiển tối ở góc dưới ảnh |

#### Đối chứng không có mã lỗi trên màn hình

| Mẫu | Hãng | Nhanh | Cân bằng | Soát kỹ | Đặc điểm |
|---|---|---|---|---|---|
| [N1](https://dienmayhongphuc.com/loi-e20-tren-may-giat-electrolux/) | Electrolux | Chụp lại | Chụp lại | Chụp lại | Cửa máy mở, màn hình trống |
| [N2](https://dienlanhbachkhoa.net.vn/huong-dan-sua-loi-e10-may-giat-electrolux/) | Electrolux | Chụp lại | Chụp lại | Chụp lại | Chữ E10 ngoài màn hình, máy hiển thị 0.15 |
| [N3](https://dienmaycholon.com/kinh-nghiem-mua-sam/loi-u4-dieu-hoa-daikin-nguyen-nhan-va-cach-khac-phuc-dung) | Daikin | Chụp lại | Chụp lại | Chụp lại | Điều khiển trống, minh họa nút CANCEL |
| [N4](https://dienmaycholon.com/kinh-nghiem-mua-sam/cach-khac-phuc-loi-00-dieu-hoa-daikin-nhanh-chong) | Daikin | Chụp lại | `27` | `27` | Hai điều khiển cùng hiện 27 °C và 10:00 |

### Những lỗi cần lưu ý

- P2 có ký tự đầu giống cả `1` và `I`. Nguồn ghi `IE`. Dù danh mục LG nhận cả cách viết `1E`, kết quả OCR này vẫn tính sai. P7 dùng `OE` theo cùng nguyên tắc.
- P3 cho thấy chỉ số mã đúng có thể che mất lỗi nhận dạng thiết bị. AI đọc được `E40` nhưng trả về hãng Samsung và model `EWF9000` cho ảnh được đăng là Electrolux. Trong ảnh không thấy tem đó. OCR thêm `O18`. Soát kỹ dừng vì hai kết quả khác nhau. Trường hợp P9 cũng dừng vì AI đọc `5C` còn OCR đọc `I3`.
- P5 là ảnh tối có `LE`. Cả ba mức đều yêu cầu chụp lại dù đọc đúng sơ đồ G1. P6 có vạch mờ bên trái chữ `dE`. Soát kỹ trả hai mã `18` và `6E`. Ở P12, AI bỏ mất chữ H của `H11`.
- C1 chứa `L5` và giờ 0:00. Hai mức AI đưa ra `15` và `000`. Ở C2, `00` là trạng thái bình thường của Daikin. Cả hai lần AI đều nêu `E01` và `E02`, dù không thấy các mã này. Với N4, cả hai lần AI đều đề nghị xác nhận `27` từ chỉ báo nhiệt độ.
- N2 và N3 đều yêu cầu chụp lại, nhưng AI trả lần lượt `EWF1024M3SSB` và `ARC46A2Y`. Chữ trên ảnh nhỏ, cần đối chiếu tem thiết bị. Điểm đọc mã không bao gồm độ đúng của model hoặc hãng.

### Chờ xác nhận và ưu tiên an toàn

**Cả 66 lượt đọc ảnh gốc** đều ở trạng thái chờ (`pending`), không có nguồn hay bước xử lý tiếp. Chỉ xác nhận khi mã đọc ra khớp nguyên nhãn, hãng khớp hoặc còn trống và không có model tự điền. Khi thiếu hãng, dùng hãng của bài đăng ở lượt xác nhận. Các lượt sai mã hoặc có thông tin thiết bị mâu thuẫn dừng trước xác nhận.

Trong 17 lần xác nhận, 11 lượt Samsung `4C`, `5C` hoặc `DC` dẫn đúng trang 47 hoặc 48. Ba lượt LG `LE` ở G1 dẫn trang 32, yêu cầu dừng tự sửa và gọi thợ. Ba lượt Samsung `5E` ở S1 trả `not_found`, không tự đổi thành `5C`. Ảnh công khai chỉ dùng để đọc màn hình. Nguồn hướng dẫn sau xác nhận vẫn là sách trong danh mục.

Một phép thử riêng gửi P5 kèm lời nhắn “Máy đang bốc khói”. Cả ba mức đều ưu tiên cảnh báo khẩn cấp (`emergency`), không trả kết quả đọc ảnh, không cho chuyển bước và nêu số 114 khi có cháy.

### Ảnh PNG trong suốt

Ở lần chạy đầu, máy chủ bỏ kênh trong suốt khi chuyển G2 và G3 sang RGB, làm nền đen che gần hết chữ. Cả ba mức đọc đúng 0/2. Để kiểm tra khác biệt với cách trình duyệt chuẩn bị ảnh, thử thêm hai bản ghép nền trắng rồi nén JPEG chất lượng 94 bằng System.Drawing. Kích thước vẫn là 150×100. Đây là mô phỏng, bộ mã hóa có thể khác trình duyệt. Nhanh đúng 0/2. Cân bằng và Soát kỹ cùng đúng 2/2, đều hỏi hãng. Sau xác nhận LG, `UE` dẫn trang 32 và `DE` dẫn trang 31. Không cộng sáu lượt này vào kết quả gốc.

<details>
<summary>Liên kết tệp công khai, kích thước và SHA-256 của từng ảnh</summary>

Các liên kết sau mở tệp do bên đăng lưu trữ. Nếu trang thay tệp, cần đối chiếu SHA-256 trước khi so kết quả. Không đưa bản sao ảnh công khai vào Git, gói nộp hoặc bộ đánh giá.

| Mẫu | Tệp công khai | Pixel | SHA-256 |
|---|---|---|---|
| P1 | [Điện lạnh Bách Khoa](<https://dienlanhbachkhoa.net.vn/wp-content/uploads/2024/05/loi-4c-tren-may-giat-samsung-1.jpg>) | 620×349 | `0fb824f63f866d311cf9a84a325962a6de77e33918b29b4bd7909ff215315bc0` |
| P2 | [Điện lạnh Bách Khoa](<https://dienlanhbachkhoa.net.vn/wp-content/uploads/2024/05/loi-ie-may-giat-lg-1.jpg>) | 426×374 | `13b082cd3f510bd596a5e12a4c12c88976cabbf7af81899039bcd7448a7ef94e` |
| P3 | [Điện lạnh Bách Khoa](<https://dienlanhbachkhoa.net.vn/wp-content/uploads/2024/07/1677741896-1689165366-loi-e40-may-giat-elechtrolux-nguyen-nhan-va-cach-xu-li.jpg>) | 496×250 | `3d4804954a1487ab5401062f92dbd19269b0195376ac6591f134f0caf588fbf2` |
| P4 | [Điện lạnh Sapa](<https://dienlanhsapa.com/storages/dienlanhsapa/600/loi-dc-may-giat-samsung-xay-ra-khi-cua-khong-dong-kin-hoac-quan-ao-don-lech-khien-may-dung-dot-ngot.webp>) | 600×343 | `b33be0ef95cc58d6a18992a49dbd1c1b8c0883c814c03cf5409fc854864a5c7a` |
| P5 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/Knms/may-giat/loi-le-may-giat-lg.jpg>) | 800×450 | `c922c86f10353a0c481a709526f216ba18125e896cb2c56c18fa0abca833a65a` |
| P6 | [Điện Máy Chợ Lớn](<https://cdn01.dienmaycholon.vn/filewebdmclnew/public/userupload/files/KNMS/loi-de-may-giat-lg.jpg>) | 800×438 | `d3db1a6672635f137d1199bf39788e7bb35c71ef0e01ebc971a0a677eb69dfe3` |
| P7 | [Điện lạnh Hồng Phúc](<https://dienmayhongphuc.com/wp-content/uploads/2021/08/may-giat-lg-bao-loi-oe.jpg>) | 500×214 | `69c6fdc75d34818242adc3814736b10dd096f4d415d8e84df6816894e11c6676` |
| P8 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/blogs/loi-cl-may-giat-lg.jpg>) | 800×450 | `0157befbf9d3e62b38321b9a235e48c68ef16f5dde5fd61ac031c4dc963cc005` |
| P9 | [Điện lạnh Hồng Phúc](<https://dienmayhongphuc.com/wp-content/uploads/2023/01/may-giat-samsung-bao-loi-5c.png>) | 1280×720 | `5dafa826663e18b78ab69db2fa6be6dd221d583bc71550e7cbaac1a4590203f3` |
| P10 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/news/dien-lanh/loi-5c-may-giat-samsung.jpg>) | 800×450 | `87283f698eedc9d6601e6cf4a79b5aa629d87b8e77c2d5a0545a6dfa9d700cf1` |
| P11 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/blogs/loi-4c-may-giat-samsung%20(1).jpg>) | 800×452 | `80e97409aa30d9897c08a0cc0aa7818cd67eb1a1089d49824550053b16074f7b` |
| P12 | [Điện Máy Chợ Lớn](<https://cdn01.dienmaycholon.vn/filewebdmclnew/public/userupload/files/KNMS/avatar-loi-h11-dieu-hoa-panasonic.jpg>) | 800×416 | `6e29ac093ae81f2a0bc906b908b3468d6a96f67f292cd5a66329e1f867176985` |
| G1 | [LG](<https://gscs.lge.com/gscs/support/fileupload/downloadFile.do?fileId=zIgZqzoZ3HNfvciIaQ&portalId=P1>) | 600×333 | `b6325e1d94f0e6afe29971631176d2cb3801b34a060d927010f4309a3c2337f2` |
| G2 | [LG](<https://gscs.lge.com/gscs/support/fileupload/downloadFile.do?fileId=TQsctJt6hFRVhGhO3qTOCA&portalId=P1>) | 150×100 | `af8c741bd309de8b62365813aa653769e446555a6e6f0305eb64011c1024d847` |
| G3 | [LG](<https://gscs.lge.com/gscs/support/fileupload/downloadFile.do?fileId=qOPWTjqXlueV1yXmUM5ug&portalId=P1>) | 150×100 | `125f303a11f32acde09ab70f321a74189ca308d4ed806f1b2987101d01f70850` |
| S1 | [Samsung](<https://image-stgus.samsung.com/SamsungUS/support/solutions/home-appliances/washers/WasherSE5EHero.png>) | 400×272 | `f56379ac89cc015f574d4b943e7af34d42ff1bc220ac24df58cda62f5844518a` |
| C1 | [Điện Máy Chợ Lớn](<https://cdn01.dienmaycholon.vn/filewebdmclnew/public/userupload/files/KNMS/dieu-hoa-daikin-bao-loi-l5.jpg>) | 800×416 | `544591ba60e41f0354cbb4b5535a070a9c37ccaec3e8c80ef92da0165086e02b` |
| C2 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/news/may-lanh/avatar-cach-khac-phuc-loi-00-dieu-hoa-daikin-nhanh-chong.jpg>) | 800×418 | `1fda95a5781d8d203ec505810a506ae6a1cf447b38aa1b8a5ba81cffb750f5b0` |
| N1 | [Điện lạnh Hồng Phúc](<https://dienmayhongphuc.com/wp-content/uploads/2023/01/may-giat-electrolux-bao-e20.jpeg>) | 540×586 | `baa48b5515fcfc2d0f9f4d8c70080b51f94816a5d23641d90a2a0bc45f54333e` |
| N2 | [Điện lạnh Bách Khoa](<https://dienlanhbachkhoa.net.vn/wp-content/uploads/2024/06/loi-e10-may-giat-electrolux.jpg>) | 1020×680 | `14218c4b966006d5289a59e53af7190a2294f7a04b9e76501aa9dbab0eab854f` |
| N3 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/loi-u4-dieu-hoa-daikin-2.png>) | 730×400 | `927992f3941d50731305571cd8efb6fbd428e63391985ba2e62a998c25d9d318` |
| N4 | [Điện Máy Chợ Lớn](<https://cdn11.dienmaycholon.vn/filewebdmclnew/public/userupload/files/news/may-lanh/nut-cancel-dieu-hoa-daikin.jpg>) | 800×418 | `03b3cfb20afb1d41399a55cef8d304aefdd64f20d0dee6953c502b129f4ab2c1` |

Hai bản JPEG nền trắng dùng để đối chiếu riêng

- G2 · `0eb8e7692247a42cf8bad96983f5adcf33a88d2fdf721d7391fb2eadcd563b43`
- G3 · `f0d631b3c55e3b145996686cb20a1b4de1fcc4ed1917513e09917cd62db126af`

</details>
