# Mở Nhà Mình trên điện thoại

**Đã có link khách?** Chạm vào link hoặc quét QR rồi mở bằng Safari hay Chrome. Dùng được qua 4G, 5G và Wi-Fi khác. Điện thoại không cần đăng nhập, cài ứng dụng hay dùng Tailscale.

Với **Link khách · Microsoft**, lần đầu có thể gặp [trang xác nhận của Microsoft](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/security#anti-phishing-protection). Kiểm tra đúng link người quen vừa gửi rồi nhấn **Continue**.

**Tải ứng dụng và vào chat là hai việc riêng.** [Bản phát hành trên GitHub](https://github.com/maousekai/rag-thiet-bi/releases/tag/v2.1.0) dành cho người muốn chạy máy chủ của riêng mình. Để dùng máy chủ của người quen, chỉ cần link hoặc QR còn hiệu lực do họ cấp. Người tải EXE không nhận được mã mời đang dùng trên máy khác.

**Gửi ảnh.** Chụp toàn máy nếu chưa rõ loại. Nếu thấy ký hiệu, nhấn **Thêm ảnh**, chọn **Khoanh mã** và kéo vùng chọn quanh cả dãy. Giữ lại chữ nhỏ và dấu gạch nối. Kiểm tra hãng, model và mã trước khi nhấn xác nhận. Che số sê-ri, khuôn mặt và thông tin riêng. Nếu ứng dụng nhận sai, sửa lại hoặc gõ mã trực tiếp.

## Tạo mã QR trên máy Windows

1. Mở **NhaMinh.exe**. Với bản đầy đủ, giữ **LM Studio · Qwen 4B** và **Tìm kiếm nâng cao**. Máy mới cần [thiết lập lần đầu](windows.md).
2. Trong **Dùng trên thiết bị khác**, chọn **Link khách** rồi nhấn **Chạy đầy đủ**. Nếu web đã chạy, chỉ cần chuyển sang **Link khách**.
3. Đợi mã hiện trong Nhà Mình. Bấm vào QR để phóng to hoặc **Lưu ảnh QR**. Dùng **Sao chép link** để gửi riêng. Địa chỉ `127.0.0.1` trong Edge chỉ dùng được trên máy chủ.
4. Nhấn **Mở thử** để kiểm tra. Trên điện thoại, thử hỏi “Máy giặt Samsung báo 4C” qua 4G. Xem câu trả lời có **Nguồn · trang 47**.

## Giữ hoặc kết thúc phiên

Giữ máy tính bật, có mạng và không ngủ. Bạn có thể thu nhỏ Nhà Mình hoặc đóng thẻ Edge.

- **Ngắt link** thu hồi quyền khách và giữ web trên máy. Để đổi QR, đợi ngắt xong rồi chọn lại **Link khách**.
- **Tắt hệ thống**, đóng Nhà Mình hoặc tắt máy sẽ dừng cả web lẫn link. Điện thoại có thể còn hiện tin cũ. Lần sau lấy mã mới.
- **Ai có QR hoặc link đầy đủ đều có thể chat.** Sau dấu `#` là mã mời. Khi vào chat, trình duyệt dùng cookie và gỡ mã khỏi địa chỉ. Nếu gửi nhầm, nhấn **Ngắt link** ngay.

## Điện thoại chưa vào được

| Dấu hiệu | Cách xử lý |
| --- | --- |
| Camera không đọc được QR | Nhấn vào mã để phóng to, hướng camera chính diện và lấy trọn viền trắng. Hoặc mở link được sao chép từ ứng dụng. |
| Trang hiện ô **Liên kết mời**, link thiếu phần sau `#` | Dán nguyên link lấy từ **Sao chép link** của cùng phiên rồi nhấn **Mở trò chuyện**. Nếu đã đổi mã, mở trực tiếp link mới. |
| Trang trở về ô nhập sau khi mở link | Mở bằng trình duyệt chính trên điện thoại và cho phép cookie cùng JavaScript cho trang này. |
| Mất mạng hoặc quá nhiều lượt mở | Đợi một lát rồi nhấn **Thử lại**. Nếu trang chưa tải, đổi giữa Wi-Fi và dữ liệu di động rồi quét lại. |
| Bị yêu cầu đăng nhập Microsoft | Kiểm tra máy chủ đang chọn **Link khách**. Tùy chọn **Microsoft riêng tư** yêu cầu đăng nhập trên từng thiết bị. Không chia sẻ mật khẩu. |
| Máy tính có chat nhưng chưa có mã | Chờ ứng dụng kiểm tra Internet. Nếu có nút **Sao chép link**, dùng link trước. |
| Link cũ đã dừng | Kiểm tra máy tính còn thức và ứng dụng đang chạy. Nếu đã ngắt, lấy mã mới. Xem [lỗi Windows](windows.md#xử-lý-sự-cố). |

## Kết nối và quyền riêng tư

**Link khách** thử [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) trước. Nếu mạng chặn Cloudflare lúc tạo link, ứng dụng có thể thử Microsoft Dev Tunnels khi máy chủ đã cài công cụ và đăng nhập. Kết nối dự phòng tạo một đường tạm mới, giữ nguyên quyền của đường Microsoft riêng tư. Khách vẫn cần mã mời trong link hoặc QR.

Tin nhắn, ảnh và câu trả lời đi qua nhà cung cấp ghi cạnh mã QR. Việc tra cứu và chạy mô hình diễn ra trên máy Windows. Link khách chỉ mở cổng chat giới hạn, giữ riêng Gradio, API mô hình và các nút điều khiển. Hãy che thông tin cá nhân trước khi gửi ảnh. Không đăng link, QR hoặc thông tin đăng nhập vào báo lỗi.

Cả hai dịch vụ đều dành cho thử nghiệm và có thể gián đoạn. Khi dùng Microsoft dự phòng, tham số `--expiration 1h` tính từ lúc đường kết nối không còn hoạt động. Hoạt động mới sẽ dời mốc này. Ứng dụng thu hồi mã ngay khi ngắt link. [Xem cách Microsoft tính thời hạn](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/faq#when-are-unused-dev-tunnels-deleted).

## Các lựa chọn khác

- **Chỉ máy này** dùng tại máy Windows và là mặc định trên máy mới. Nếu đã có mạng riêng [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve), hãy kiểm tra quyền của mạng đó trước khi dùng. Để chia sẻ nhanh bằng QR, chọn **Link khách**.
- **Microsoft riêng tư** chỉ dùng với LM Studio. Chọn chế độ này, nhấn **Đăng nhập Microsoft** trên máy chủ nếu được nhắc. Sau khi quét QR, đăng nhập trên điện thoại bằng tài khoản đã tạo đường dẫn. Ứng dụng đặt hạn 30 ngày không hoạt động cho định danh riêng. Khi máy chủ tắt, thiết bị khác không thể chat.

Để chuẩn bị Microsoft trên máy chủ, xem [hướng dẫn cài đặt](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/get-started) và [điều khoản](https://aka.ms/devtunnels/tos). Nếu chưa có công cụ, chạy `winget install --id Microsoft.devtunnel --exact` trong PowerShell. Mở lại PowerShell, dùng `devtunnel user show` để kiểm tra và `devtunnel user login` nếu cần [đăng nhập](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/cli-commands#manage-user-credentials). Chỉ chủ máy thực hiện bước này để chuẩn bị kết nối khách dự phòng.
