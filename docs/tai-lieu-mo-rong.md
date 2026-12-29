# Tài liệu tiếng Việt mở rộng

[Thư viện của ứng dụng](../src/library/extra_manuals.json) bổ sung **19 sách và 57 model**. Trong đó có 35 máy giặt và 22 điều hòa. Mỗi mục tra cứu ghi rõ ấn bản và số trang trong tệp PDF, tính trang bìa là trang 1. Các sách song ngữ có thể đánh số lại từ đầu ở phần tiếng Việt.

Cùng với [10 sách gốc](nguon.md), ứng dụng có 29 sách cho 93 model. Phần mở rộng nằm riêng ngoài `data/`. Kết quả đánh giá đã khóa chỉ áp dụng cho bộ gốc.

## Phạm vi

| Hãng | Thiết bị | Sách | Model | Dòng mã theo sách | Hướng dẫn theo sách | Mã bổ sung so với bộ gốc |
|---|---|---:|---:|---:|---:|---|
| LG | Máy giặt | 4 | 11 | 64 | 68 | DE1, DE2, DE4, DHE, FF, LE1, PF, VS |
| Samsung | Máy giặt | 6 | 17 | 84 | 111 | 3CP, 9C4, AC, CL, DC3, LC1, TC1, UC |
| Electrolux | Máy giặt | 3 | 7 | 12 | 63 | LOC |
| Panasonic | Điều hòa | 4 | 12 | 226 | 105 | H79, H81, H86 |
| Daikin | Điều hòa | 2 | 10 | 59 | 62 | CC, J8 |
| **Tổng** | | **19** | **57** | **445** | **409** | **22 cặp hãng và mã mới** |

Một mã xuất hiện trong ba sách được tính là ba dòng vì ý nghĩa, bước xử lý hoặc trang dẫn có thể khác nhau. Bỏ trùng theo hãng và mã còn 142 cặp trong phần mở rộng và 153 cặp khi gộp cả hai bộ. Trong số đó có cả thông báo trạng thái như khóa trẻ em. Hướng dẫn gồm các thao tác và hiện tượng đã chọn, chẳng hạn như hẹn giờ, chỉnh chế độ, vệ sinh lồng giặt và đọc đèn báo.

## Đối chiếu nguồn

Ngày 28/12/2026, cả 19 đường dẫn đều trả về PDF khớp SHA-256 với bản dùng để soạn. Có 13 tệp trên máy chủ của hãng và 6 tệp hướng dẫn của hãng do FPT Shop lưu trữ. Tổng cộng 191 trang được dẫn trong các mục tra cứu.

Trong các bảng dưới đây, bấm cột đầu để tải đúng PDF. Số trang ở hai cột giữa chỉ những trang đã dùng. Cột cuối ghi 12 ký tự đầu của SHA-256 để nhận ra ấn bản, giá trị đầy đủ nằm trong trường `sha256` của thư viện.

### LG

Đối chiếu từng model với bìa. Hai máy dòng G4 có chức năng sấy. Không chuyển mã hoặc chương trình sấy sang các dòng S4.

| Tệp PDF | Model | Trang mã | Trang hướng dẫn | Đầu SHA-256 |
|---|---|---|---|---|
| [Cửa trước · 48 trang](https://gscs-b2c.lge.com/open/downloadFile?fileId=QlqyjyuBeGEs4uXEKNi0g) | FV1410S4P, FV1411S4P, FV1410S4W1, FV1410S4M1, FV1412S4W | 31, 37, 40–41 | 26, 29–31, 36–37, 41–42 | `44b5a3897207` |
| [Cửa trước · 52 trang](https://gscs-b2c.lge.com/open/downloadFile?fileId=m3JnmGA8SJdY7KdJ5eVzLA) | FV1409S4W, FV1408S4W, FV1408S4V | 29, 36, 42–43 | 23, 27–29, 36 | `04c289ebc7ad` |
| [Cửa trước · 48 trang](https://gscs-b2c.lge.com/open/downloadFile?fileId=ryP3LFad5aTfsXQ6He3pTg) | FV1408G4W, FV1409G4V | 33, 39, 41–42 | 26, 30–33, 39, 43 | `39de155f327b` |
| [Cửa trên · 40 trang](https://gscs-b2c.lge.com/open/downloadFile?fileId=XWlTOuEYAQnqH4xIcEg) | T2313VSAB | 25, 31–32 | 22–26, 28–29, 33 | `6977d76027ee` |

### Samsung

Bấm từng model để xem trang hỗ trợ Samsung Việt Nam. Với cả 17 model, mục hướng dẫn sử dụng có tiếng Việt trên trang hỗ trợ trỏ đến đúng tệp của hàng tương ứng. Tên tra cứu bỏ hậu tố thị trường `/SV` hoặc `SV` ở cuối.

| Tệp PDF | Model | Trang mã | Trang hướng dẫn | Đầu SHA-256 |
|---|---|---|---|---|
| [Cửa trên · 96 trang](https://downloadcenter.samsung.com/content/UM/202506/20250618100022942/DC68-04440B-03_IB_WA5000C_BETTER_EN_VN_250610.pdf) | [WA10CG5745BD](https://www.samsung.com/vn/support/model/WA10CG5745BDSV/), [WA12CG5745BV](https://www.samsung.com/vn/support/model/WA12CG5745BVSV/), [WA14CG5745BV](https://www.samsung.com/vn/support/model/WA14CG5745BVSV/) | 79, 92–94 | 75–76, 78–81, 92 | `abc102f9a1a2` |
| [Cửa trên · 48 trang](https://downloadcenter.samsung.com/content/UM/202210/20221026120623466/WA5000T_BEST_UM_DC68-04151D-01_VI_20220531.pdf) | [WA12T5360BY](https://www.samsung.com/vn/support/model/WA12T5360BY/SV/), [WA12T5360BV](https://www.samsung.com/vn/support/model/WA12T5360BV/SV/) | 30, 42–44 | 27, 29–32, 42 | `65ebff647ce3` |
| [Cửa trước · 112 trang](https://downloadcenter.samsung.com/content/UM/202103/20210303131019487/WW3000TM_8-9KG_Vietnam_8C104-000556_EN_VN_R.pdf) | [WW90T3040WW](https://www.samsung.com/vn/support/model/WW90T3040WW/SV/), [WW80T3020WW](https://www.samsung.com/vn/support/model/WW80T3020WW/SV/) | 105–106 | 88, 92–95 | `cdd287b7b7b7` |
| [Cửa trước · 144 trang](https://downloadcenter.samsung.com/content/UM/202106/20210614102526143/U-PJT_WASHER-AD_SEHC_DC68-04284L-00_EN_VI.pdf) | [WW90TP44DSH](https://www.samsung.com/vn/support/model/WW90TP44DSH/SV/), [WW10TP44DSB](https://www.samsung.com/vn/support/model/WW10TP44DSB/SV/), [WW10TP44DSH](https://www.samsung.com/vn/support/model/WW10TP44DSH/SV/), [WW90TP44DSB](https://www.samsung.com/vn/support/model/WW90TP44DSB/SV/) | 136–137 | 107–108, 110–112, 115–117, 123, 135 | `cd5d333f7bd1` |
| [Cửa trước · 140 trang](https://downloadcenter.samsung.com/content/UM/202105/20210518182507307/U-PJT_WASHER-MD_SEHC_DC68-04220N-00_EN_VN_UPDATE_160321.pdf) | [WW90TP54DSH](https://www.samsung.com/vn/support/model/WW90TP54DSH/SV/), [WW10TP54DSB](https://www.samsung.com/vn/support/model/WW10TP54DSB/SV/), [WW10TP54DSH](https://www.samsung.com/vn/support/model/WW10TP54DSH/SV/), [WW90TP54DSB](https://www.samsung.com/vn/support/model/WW90TP54DSB/SV/) | 134–135 | 106–107, 109–110, 114–115, 117–118, 122, 133 | `f0a9736c8c2c` |
| [Cửa trước · 136 trang](https://downloadcenter.samsung.com/content/UM/202505/20250530134505574/OID79797_IB_D-PJT_WASHER-MD_SimpleUX_EN_VN_250401.pdf) | [WW10DG6U34LE](https://www.samsung.com/vn/support/model/WW10DG6U34LESV/), [WW10DG6U34LB](https://www.samsung.com/vn/support/model/WW10DG6U34LBSV/) | 128–129 | 103, 105–106, 110–111, 116, 127 | `d98f9fffcc93` |

### Electrolux

Đối chiếu dòng DQWB trên bìa, dòng P5 ở [trang 16](https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf9023p5wc/ewf9023p5wc-um-vi.pdf#page=16) và EWF1142R9SC ở [trang 28](https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf1142r9sc/2410026nqb.pdf#page=28). Riêng EWF1142R9SC có 29 hướng dẫn, trong đó có xử lý hiện tượng ở trang 56–58. Sách này chưa có mã được xác minh nên giữ `codes` rỗng. Không lấy E11, E21 từ sách EWF1141R9SB.

| Tệp PDF | Model | Trang mã | Trang hướng dẫn | Đầu SHA-256 |
|---|---|---|---|---|
| [Cửa trước · 68 trang](https://www.electrolux.vn/globalassets/appliances/accessories/washing-machines/ewf9025dqwb/um-ewf9025dqwb.pdf) | EWF9025DQWB, EWF1025DQWB | 45, 57 | 43–46, 49, 58 | `899d4bee4f7a` |
| [Cửa trước · 39 trang](https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf9023p5wc/ewf9023p5wc-um-vi.pdf) | EWF9023P5WC, EWF9023P5SC, EWF1023P5WC, EWF1023P5SC | 34–35 | 16–17, 19–21, 24–25, 29, 35 | `83b7d9c828b8` |
| [Cửa trước · 64 trang](https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf1142r9sc/2410026nqb.pdf) | EWF1142R9SC | — | 26–29, 35–38, 48, 56–58 | `9686d977399e` |

### Panasonic

Chỉ nhận mã dàn lạnh CS ghi trên bìa. Sách RU/LU ghi AKH-8, còn sách XU chỉ ghi XU9 và XU12. Không suy ra CKH-8, XU18 hoặc XU24 từ tên sản phẩm trên trang bán lẻ. Bảng chẩn đoán của hãng lưu ý một số mã có thể không áp dụng cho từng máy.

| Tệp PDF | Model | Trang mã | Trang hướng dẫn | Đầu SHA-256 |
|---|---|---|---|---|
| [Dàn lạnh · 24 trang](https://cdn2.fptshop.com.vn/Operating_Instructions_RU_9_12_18_5c76d5552c.pdf) | CS-RU9AKH-8, CS-RU12AKH-8, CS-RU18AKH-8, CS-LU9AKH-8, CS-LU12AKH-8, CS-LU18AKH-8 | 10 | 2–6, 8–10 | `b5054bbec248` |
| [Dàn lạnh · 24 trang](https://cdn2.fptshop.com.vn/Operating_Instructions_RAC_CS_U9_12_BKH_8_61b0443589.pdf) | CS-U9BKH-8, CS-U12BKH-8 | 11 | 2–7, 9–11 | `a9a4ba4ab49d` |
| [Dàn lạnh · 24 trang](https://cdn2.fptshop.com.vn/Operating_Instructions_RAC_CS_U18_24_BKH_8_700087dbc7.pdf) | CS-U18BKH-8, CS-U24BKH-8 | 11 | 2–7, 9–11 | `3a89a4ff53cd` |
| [Dàn lạnh · 24 trang](https://cdn2.fptshop.com.vn/Operating_Instructions_RAC_CS_XU_BKH_8_845538ab06.pdf) | CS-XU9BKH-8, CS-XU12BKH-8 | 11 | 2–7, 9–11 | `6955e9c42b7a` |

### Daikin

Đối chiếu danh sách máy ở bìa. [Trang PDF 64](https://cdn2.fptshop.com.vn/Daikin_cc48d1b29c_8f8760259e.pdf#page=64) là trang in 30 của sách FTKB/ATKB. [Trang PDF 65](https://cdn2.fptshop.com.vn/HDSD_ATHF_FTHF_2535_XVMV_d0fc9a4134.pdf#page=65) là trang in 31 của sách FTHF/ATHF. E8 có trong bảng đầu, còn CC và J8 có trong bảng sau. Chỉ sách FTHF/ATHF ở đây có hướng dẫn sưởi.

| Tệp PDF | Model | Trang mã | Trang hướng dẫn | Đầu SHA-256 |
|---|---|---|---|---|
| [Dàn lạnh · 68 trang](https://cdn2.fptshop.com.vn/Daikin_cc48d1b29c_8f8760259e.pdf) | FTKB25ZVMV, FTKB35ZVMV, FTKB50ZVMV, FTKB60ZVMV, ATKB25ZVMV, ATKB35ZVMV | 64 | 42–51, 53–55, 60–62, 64 | `95ac3cfe909d` |
| [Dàn lạnh · 68 trang](https://cdn2.fptshop.com.vn/HDSD_ATHF_FTHF_2535_XVMV_d0fc9a4134.pdf) | FTHF25XVMV, FTHF35XVMV, ATHF25XVMV, ATHF35XVMV | 65 | 42–51, 53–56, 61–63, 65 | `428eede1fefe` |

## Các trường hợp cần đúng model

- **LG dE và AE.** [FV1410S4P](https://gscs-b2c.lge.com/open/downloadFile?fileId=QlqyjyuBeGEs4uXEKNi0g#page=41) và [FV1408G4W](https://gscs-b2c.lge.com/open/downloadFile?fileId=ryP3LFad5aTfsXQ6He3pTg#page=42) báo cảm biến cửa với dE, dE1, dE2, dE4. Ở [FV1409S4W](https://gscs-b2c.lge.com/open/downloadFile?fileId=m3JnmGA8SJdY7KdJ5eVzLA#page=43), ba mã đầu liên quan đến cửa mở, còn dE4 liên quan đến cảm biến. AE ở các máy cửa trước này báo rò nước. Ở T2313VSAB, [dE liên quan đến nắp](https://gscs-b2c.lge.com/open/downloadFile?fileId=XWlTOuEYAQnqH4xIcEg#page=31) và [AE liên quan đến ly hợp](https://gscs-b2c.lge.com/open/downloadFile?fileId=XWlTOuEYAQnqH4xIcEg#page=32).
- **Khóa trẻ em.** Ở FV1410S4P, [bật khóa](https://gscs-b2c.lge.com/open/downloadFile?fileId=QlqyjyuBeGEs4uXEKNi0g#page=30) và [mở khóa](https://gscs-b2c.lge.com/open/downloadFile?fileId=QlqyjyuBeGEs4uXEKNi0g#page=31) nằm ở hai trang khác nhau. [Sách FV1408G4W](https://gscs-b2c.lge.com/open/downloadFile?fileId=ryP3LFad5aTfsXQ6He3pTg#page=33) ghi máy ở trạng thái tắt trước cả hai thao tác. Không suy rộng điều kiện này sang máy khác. Ở [Samsung WA12T5360BY](https://downloadcenter.samsung.com/content/UM/202210/20221026120623466/WA5000T_BEST_UM_DC68-04151D-01_VI_20220531.pdf#page=30), CL còn liên quan đến xả nước bảo vệ trẻ em.
- **Samsung LC.** Các sách [WA10CG5745BD](https://downloadcenter.samsung.com/content/UM/202506/20250618100022942/DC68-04440B-03_IB_WA5000C_BETTER_EN_VN_250610.pdf#page=93) và [WA12T5360BY](https://downloadcenter.samsung.com/content/UM/202210/20221026120623466/WA5000T_BEST_UM_DC68-04151D-01_VI_20220531.pdf#page=44) mô tả đầu ống xả đặt trên sàn. Sách cửa trước như [WW90TP44DSH](https://downloadcenter.samsung.com/content/UM/202106/20210614102526143/U-PJT_WASHER-AD_SEHC_DC68-04284L-00_EN_VI.pdf#page=136) yêu cầu đầu ống không nằm trên sàn. Cần xác định đúng dòng trước khi hướng dẫn kiểm tra.
- **Samsung DC1, DC3 và 9C4.** [DC1 ở WA10CG5745BD](https://downloadcenter.samsung.com/content/UM/202506/20250618100022942/DC68-04440B-03_IB_WA5000C_BETTER_EN_VN_250610.pdf#page=93) liên quan đến nắp chưa đóng kín. [DC1 và DC3 ở WW90TP54DSH](https://downloadcenter.samsung.com/content/UM/202105/20210518182507307/U-PJT_WASHER-MD_SEHC_DC68-04220N-00_EN_VN_UPDATE_160321.pdf#page=135) liên quan đến cơ cấu khóa cửa chính và cửa phụ. Chỉ gắn DC3 với bốn model TP54 có AddWash trong danh sách trên, đã đối chiếu [phân loại dòng máy của Điện máy XANH](https://www.dienmayxanh.com/kinh-nghiem-hay/gioi-thieu-cac-dong-may-giat-samsung-cua-truoc-nam-1346510). [9C4 ở WA12T5360BY/BV](https://downloadcenter.samsung.com/content/UM/202210/20221026120623466/WA5000T_BEST_UM_DC68-04151D-01_VI_20220531.pdf#page=43) cảnh báo rò điện, cần dừng và liên hệ bảo hành.
- **Panasonic H31, H50 và H51.** H31 ở [XU](https://cdn2.fptshop.com.vn/Operating_Instructions_RAC_CS_XU_BKH_8_845538ab06.pdf#page=11) liên quan đến cảm biến độ ẩm trong nhà, còn bảng của [U](https://cdn2.fptshop.com.vn/Operating_Instructions_RAC_CS_U9_12_BKH_8_61b0443589.pdf#page=11) và [RU/LU](https://cdn2.fptshop.com.vn/Operating_Instructions_RU_9_12_18_5c76d5552c.pdf#page=10) ghi cảm biến hồ bơi. Với H50 và H51, bảng RU/LU cùng ghi quạt thông gió bị kẹt. Bảng U và XU tách lỗi động cơ thông gió với lỗi khóa vòi phun.

## Cách kiểm tra lại một mục

1. Tìm đúng model trong `models` của [tệp dữ liệu](../src/library/extra_manuals.json). Tải PDF theo `url`, kiểm tra số trang `pages` và so toàn bộ `sha256`. Trên Windows có thể dùng `Get-FileHash -Algorithm SHA256 -LiteralPath .\sach.pdf`. Nếu tệp thay đổi, đối chiếu lại ấn bản trước khi dùng các số trang cũ.
2. Mở số trang `page` trong PDF. Đọc cả ảnh trang và lớp chữ, chú ý tiêu đề, ô gộp, biểu tượng, dòng tiếp theo và chú thích về kiểu máy. Ví dụ mã LED trong [bảng Electrolux](https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf9023p5wc/ewf9023p5wc-um-vi.pdf#page=34) có thể mất khi sao chép chữ. Với các bảng Panasonic, kiểm tra từng cột để giữ đúng hàng mã.
3. So `meaning` và `action` của dòng mã hoặc `topic` và `answer` của hướng dẫn với trang đó. Các câu trả lời được viết lại bằng tiếng Việt. Danh sách `queries` gồm những cách hỏi gợi ý cho cùng thao tác. Kiểm tra riêng các cặp bật và tắt, đặt và hủy, chỉ giũ và giũ kèm vắt.
4. Áp dụng [quy tắc dừng khi có nguy hiểm](adr/0001-an-toan.md). Lỗi động cơ như LE, lỗi điện và các trường hợp cần can thiệp bên trong máy đều chuyển sang bảo hành. Khi `danger` bằng 1, mục không có bước tự sửa. Trường `verified` bằng 1 ghi nhận đã đối chiếu khi biên soạn, không hàm ý hãng chứng nhận câu trả lời.

Chỉ lưu dữ liệu đã biên soạn và liên kết nguồn trong kho. PDF, ảnh trang và văn bản trích tạm được giữ ngoài gói bàn giao.
