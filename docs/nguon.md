# Nguồn dữ liệu và cách kiểm tra

[manifest.csv](../data/manifest.csv) lưu URL gốc, phạm vi trang tiếng Việt, số trang có bảng mã, model và SHA-256. Có 7 tệp từ máy chủ của hãng và 3 tệp hướng dẫn do nhà bán lẻ lưu trữ theo các đường dẫn của đề bài. Không kèm PDF, tệp render hoặc trọng số trong gói bàn giao. Xem nguồn ngay từ liên kết dưới câu trả lời.

| Nhóm tài liệu | Trang trong PDF | Nhận xét khi đối chiếu |
|---|---|---|
| Samsung WA14CG5886, WA12CG5886 | 47–49 | Giữ cả biến thể nhiều ký tự như 4C2, 9C1 và DC1. |
| LG dòng T25 | 31–32 | IE có hình dạng gần 1E. Ô gộp được theo dõi qua dòng, OE kéo sang trang 32. Cách mở khóa CL ở trang 25. |
| Panasonic CS-PU | 18 | Hai bảng song song. Cắt nửa trái và nửa phải trước khi đọc. Giữ chú thích về mã có thể không áp dụng cho một số máy. |
| Electrolux EWF7525DGWA | 25–26 | Mã trên hình LED bị thiếu trong lớp chữ, đối chiếu ảnh trang và nội dung cùng hàng. |
| Daikin FTKF, ATKF | 73 | Vị trí trong PDF tương ứng trang in 35. Có cách dò mã bằng CANCEL. |
| Electrolux EWF8024D3WB và EWF9024D3WB | 63–64 | Giữ trang riêng cho ấn bản này. |
| Electrolux EWF8024P5, EWF9024P5, EWF1024P5 | 67–68 | Tra theo danh sách hậu tố WB và SB đã kiểm tra. |
| Electrolux EWF9042, EWF1042, EWF1142 | 70–72 | Kiểm tra cả mã liên quan kết nối. |
| Electrolux EWF1141R9SB | 87–89 | Dùng E11, E21 theo ấn bản. Không chuyển E20 từ sách khác sang máy này. |
| Electrolux EWF9025BQWA, EWF9025BQSA | 58–59 | Giữ số trang của chính ấn bản. |

## Quy trình

1. Tải về thư mục làm việc và so SHA-256. Dừng nếu nhà cung cấp đã thay tệp.
2. Trong một bản sao riêng để khảo sát, chạy `python -m src.extract --audit`. Lệnh tạo lại `data/chunks.jsonl`. Trong `work/audit/` có lớp chữ và bảng của pdfplumber, ảnh 200 DPI và ảnh đối chiếu 400 DPI. Hai độ phân giải cho 21 trang tạo thành 42 ảnh.
3. Khi cập nhật, đối chiếu từng dòng trên ảnh. Sửa bản ghi trong [error_codes.csv](../data/error_codes.csv) và [sources.csv](../data/sources.csv). Trường `verified` ghi nhận việc soát bằng hình ảnh trong quá trình biên soạn, không đại diện cho xác nhận của hãng hoặc chuyên gia độc lập. Lệnh trích lại không tự đánh dấu verified.
4. Một dòng mã chuẩn cho mỗi bộ hãng, loại máy và mã. Cột `book` và `page` trỏ tới ấn bản đại diện. Tệp `sources.csv` xác định từng ấn bản có mã và các trang bổ sung. Cột `action` dùng dấu | phân tách bước. Những việc không an toàn bị loại khỏi hướng dẫn.
5. Mỗi thẻ [triệu chứng](../data/symptoms.csv) gắn với trang chứa tình huống và bước bên ngoài thiết bị. Phần còn lại của sách tách theo mục, giữ từng trang và vị trí từ bắt đầu trong `offsets`. Các đoạn mã, triệu chứng có thể ngắn hơn các đoạn văn. Số từ dựa trên khoảng trắng.
6. Chạy bộ kiểm thử nguồn. Chỉ tạo phép đánh giá mới trên phiên bản riêng. Không ghi đè mã khóa và báo cáo đã bàn giao.

## Kiểm tra thông tin an toàn

Các quy tắc dừng sớm xét cả nguy cơ điện khi có nước, dấu hiệu hỏng cách điện hoặc phích cắm nóng và nguy cơ rò khí. Nguồn tham khảo gồm [EVN về điện trong vùng ngập](https://www.evn.com.vn/d/vi-VN/news/EVNHCMC-huong-dan-nguoi-dan-phong-tranh-tai-nan-dien-khi-ngap-nuoc-60-2021-510057), [EVN về nguy cơ điện trong gia đình](https://www.evn.com.vn/d/vi-VN/news/Chuyen-gia-chi-cach-nhan-dien-som-nguy-co-mat-an-toan-dien-trong-gia-dinh-60-2021-508466), [EVN về nguy cơ điện giật khi chạm vỏ thiết bị](https://www.evn.com.vn/d/vi-VN/news/Co-thiet-bi-chong-giat-vi-sao-van-can-noi-dat-60-2021-509935), [Bộ Công an về rò khí](https://bocongan.gov.vn/chinh-sach-phap-luat/chi-tiet-cau-hoi/af4ad41b-17dd-423c-8d6f-bfbcbc4e9f97) và [Công báo về số gọi khẩn cấp](https://congbao.chinhphu.vn/tai-ve-van-ban-so-34-2017-tt-btc-24766-19327#page=72).
