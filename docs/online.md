# Truy cập Nhà Mình từ điện thoại hoặc máy khác

**Chỉ muốn mở web?** Trên máy giữ mô hình, chạy `Mo_Online.cmd`. Trên điện thoại, mở liên kết HTTPS hiện trong cửa sổ lệnh và đăng nhập bằng tài khoản đã tạo đường dẫn. Không cần cài LM Studio, Ollama hay Tailscale ở điện thoại khi dùng cách này.

## Phân biệt web, mã nguồn và máy chạy AI

GitHub lưu bản mã và dữ liệu đã xử lý. Clone sẽ tạo một bản độc lập. Web Gradio hiển thị hội thoại và gọi chương trình tra cứu của dự án. Bên trong, LM Studio hoặc Ollama cung cấp API trên máy chạy mô hình. Ứng dụng lọc đúng thiết bị, tra trang, kiểm tra câu trả lời, chờ xác nhận ảnh và giữ quy tắc dừng.

Cả hai công cụ đều có thể cung cấp API HTTP cho ứng dụng. LM Studio còn có LM Link để dùng mô hình từ xa trên thiết bị tương thích. Nếu chỉ chat trực tiếp với mô hình, các bước tra cứu riêng của Nhà Mình sẽ không tự chạy. Xem [LM Link](https://lmstudio.ai/docs/lmlink), [API LM Studio](https://lmstudio.ai/docs/developer/openai-compat) và [API Ollama](https://docs.ollama.com/api/openai-compatibility).

```text
Điện thoại → HTTPS riêng tư → web Nhà Mình trên 127.0.0.1:7861
                                ├─ dữ liệu đã đối chiếu + chỉ mục
                                └─ LM Studio trên 127.0.0.1:1234
```

Máy chủ cần bật, không ngủ và có mạng. GitHub hay Kaggle không duy trì máy chủ này. Lịch sử và cài đặt tách riêng theo trình duyệt và địa chỉ web. Truy cập từ xa sẽ chuyển nội dung qua hạ tầng của dịch vụ kết nối. Chỉ dùng cho việc thử nghiệm cá nhân.

## Microsoft Dev Tunnels

1. Trên Windows, mở LM Studio, hoàn tất thiết lập lần đầu và kiểm tra `Mo_LM_Studio.cmd`. Dùng mô hình có khả năng đọc ảnh. Mặc định dự án nạp Qwen3-VL-4B-Instruct, ngữ cảnh 4096, một lượt suy luận đồng thời.
2. Nếu chưa có Dev Tunnels, chạy `winget install --id Microsoft.devtunnel --exact`. Mở cửa sổ PowerShell mới. Dùng `devtunnel user show` để kiểm tra, `devtunnel user login -d` nếu cần xác thực. Nhập mã trên trang chính thức được CLI mở. Không đặt thông tin đăng nhập trong dự án.
3. Chạy `Mo_Online.cmd`. Công cụ chỉ dùng cổng 7861, kiểm tra ứng dụng, các cổng đang nghe nội bộ và quyền truy cập trước khi mở. Khi có trang cảnh báo lần đầu, đối chiếu địa chỉ với liên kết vừa in trước khi tiếp tục.
4. Muốn dừng thì chạy `Dung_Online.cmd` từ cùng thư mục hoặc nhấn Ctrl+C ở cửa sổ chạy. Nếu chế độ online tự tạo web thì sẽ đóng cả tiến trình web đó. Nếu web đã có sẵn, nó vẫn chạy tại máy. LM Studio có thể vẫn giữ mô hình trong RAM.
5. Để kiểm tra sau khi mở, chạy `.\.venv-app\Scripts\python.exe -m tools.online --check`. Một phiên là trạng thái thông thường. Hãy kiểm tra thêm từ trình duyệt chưa đăng nhập, nội dung chat phải được chặn hoặc chuyển sang đăng nhập.

Ứng dụng yêu cầu thời hạn 30 ngày khi tạo định danh. Không cam kết URL vĩnh viễn. Xem kỳ hạn thực tế bằng `devtunnel show`. Sau khi xác minh tunnel cũ đã hết hạn hoặc bị xóa, dừng bản online và đổi tên `work\online.json` thành `online-cu.json` trong cùng thư mục. Mở lại để nhận địa chỉ mới. Không chuyển tệp này giữa hai tài khoản. Xem [quyền mặc định](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/security), [lệnh và thời hạn](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/cli-commands) và [điều khoản Dev Tunnels](https://aka.ms/devtunnels/tos).

## Tailscale Serve, tùy chọn

Nếu đã dùng Tailscale trên cả hai thiết bị, dừng bản online và mở `Mo_LM_Studio.cmd`. Kiểm tra quyền trong mạng riêng của mình trước khi chia sẻ, vì thành viên khác có thể được phép vào theo chính sách mạng. Kiểm tra các dịch vụ đang chạy bằng `tailscale serve status` và `tailscale funnel status`. Nếu không xung đột và quyền đúng, chạy `tailscale serve 7861` để phục vụ web trong tailnet. Dùng địa chỉ do lệnh in ra. Nhấn Ctrl+C để kết thúc phiên chạy trước màn hình. Xem [hướng dẫn Serve](https://tailscale.com/docs/features/tailscale-serve).

Không dùng Funnel công khai cho dự án này. Giữ LM Studio và Ollama ở địa chỉ loopback. Ứng dụng dựa vào lớp đăng nhập của kết nối riêng và không có lớp tài khoản độc lập để mở công khai.

## Đổi máy chủ mô hình

- **LM Studio** dùng cổng 1234. Nếu bật xác thực, cấp `LM_API_TOKEN` cho tiến trình từ nơi lưu bí mật cá nhân. Muốn đổi cổng, đặt `RAG_PROVIDER_PORT` trước khi chạy và dùng cùng cấu hình cho lệnh kiểm tra. Có thể đặt `RAG_MODEL` đúng với định danh đã nạp. Đóng rồi mở lại ứng dụng khi đổi mô hình.
- **Ollama** dùng cổng 11434. Chạy `ollama pull qwen3-vl:4b`, rồi `Mo_Ollama.cmd`. Xem [bản 4B hỗ trợ ảnh](https://ollama.com/library/qwen3-vl:4b). Nếu muốn chuyển mô hình, kiểm tra ảnh trước khi dùng. Tên có chữ cloud bị loại khi dò bản cục bộ.
- Để kiểm tra mô hình đã có, dùng `python -m tools.check_model lmstudio` hoặc `python -m tools.check_model ollama` trong môi trường ứng dụng. Mẫu độc lập với tập chấm. Dùng `python -m tools.check_web --port 7861` để thử cả web.

Có thể dùng `RAG_LLM=api` bằng Python với `RAG_API_URL` trỏ tới máy chủ tương thích qua HTTPS, `RAG_MODEL` và `RAG_API_KEY` nếu cần. Đây là lựa chọn riêng. Kiểm tra chính sách dữ liệu của máy chủ đó. Trình mở online của dự án chỉ chấp nhận bản LM Studio cục bộ.
