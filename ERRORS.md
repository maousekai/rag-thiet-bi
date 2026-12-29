# Sổ xử lý sự cố

| Hiện tượng | Nguyên nhân hoặc bằng chứng | Cách xử lý và kết quả |
| --- | --- | --- |
| Nhận mã lạ từ hàng model dưới màn hình | Vùng cắt tự động trùng với chữ in trên tem dù ảnh nguyên khung đã có model và mã phù hợp. | Kiểm tra mã trong đúng sách khi OCR đọc rõ duy nhất một mã cùng model. Vẫn yêu cầu xác nhận. Đã thử lại LG T2512VBTB, DE, trang 31 qua web và EXE. |
| Khách chờ quá lâu khi máy chủ từ chối ảnh lớn | Kết nối trên Windows có lúc đóng trước khi trả đủ nội dung ngắn. | Gửi chung tiêu đề và nội dung trả lời. Kiểm tra lại 60 lần và chạy các ca khách. |
| Gợi nhầm mã từ ảnh không có lỗi | 1/4 ảnh đối chứng cận cảnh ở phép đo v2 bị gợi ý mã. Một số ảnh thật còn nhầm chữ O với 0. | Đối chiếu trước khi xác nhận. Dùng **Khoanh mã** hoặc nhập bằng tay. Cần thêm ảnh mới, xem [giới hạn](docs/anh-v2.md). |
| Mất mã trong lớp chữ PDF | Electrolux vẽ mã bằng hình LED. Panasonic xếp hai bảng cạnh nhau. | Xem bản render 200 và 400 DPI, tách hai nửa bảng, so mã, trang và ý nghĩa. [Chi tiết nguồn](docs/nguon.md). |
| Sai đời máy dù cùng hãng | Một số sách Electrolux dùng E10, E20, sách khác dùng E11, E21. URL EWF8025DGWA dẫn tới bìa EWF7525DGWA. | Lọc nguồn theo model, ghi chú chênh lệch bìa. Hỏi lại khi ảnh và model ghim khác nhau. |
| Nhầm ký tự trên màn hình | 1, I, 0 và O gần giống nhau. Có mã LG IE thường được gõ 1E. | Chỉ chuẩn hóa sau khi biết hãng và tìm được cách hiểu duy nhất. Yêu cầu người dùng kiểm tra. Điểm đọc ảnh đo trước xác nhận. |
| Thiếu bộ nhớ khi vừa giữ vector vừa chạy Qwen | Máy phát triển có 4 GB VRAM. | Dùng Q4_K_M kèm bộ chiếu Q8, ngữ cảnh 4096 ở LM Studio, một lượt đồng thời. Giải phóng bộ mã hóa ONNX khi rảnh. Bản GPU đánh giá tách riêng. |
| Python báo lỗi quyền hoặc mất tệp thực thi trong môi trường cũ | Đường dẫn thực thi không còn khả dụng. Chưa xác định nguyên nhân hệ thống. | Tạo `.venv-app` bằng Python 3.12.10 chính thức, cài lại gói đã ghim. Không cần thay đổi bảo vệ của Windows. |
| Không đọc được ảnh dù mô hình trả lời chữ | Thiếu hỗ trợ ảnh hoặc bộ chiếu không đúng bản. | Xem `lms ps`, kiểm tra Qwen3-VL và mmproj. Thử `python -m tools.check_model lmstudio`. Khi máy chủ lỗi, bản chat có OCR dự phòng và thông báo. |
| Gradio không khởi động với cài đặt cũ | API phiên bản 6 đã đổi cách ẩn thao tác. | Ghim Gradio 6.17.3. Bản chat dùng HTML và hàm phía máy chủ. Bản tương thích dùng `api_visibility="private"`. |
| Nút bước tiếp bỏ qua nội dung nguy hiểm vừa gõ | Nhánh thao tác từng chỉ đọc trạng thái cũ. | Kiểm tra nội dung mới trước nút, chặn tiếp tục sau nguy hiểm. Có kiểm thử tự động và kiểm chứng trên hai tab Edge. |
| Mất mã rõ khi ảnh còn ký tự mờ | Kết quả nhiều mã bị gộp thành một lựa chọn. | Tách từng ô. Giữ mã rõ, chặn nếu bỏ sót mã nguy hiểm trong danh sách. |
| Chứng chỉ TLS khi gọi dịch vụ ngoài | Kho chứng chỉ Python và hệ điều hành có thể khác nhau. | Công cụ tải và CLI Kaggle dùng truststore. Giữ kiểm tra TLS. Nếu đã hết phiên, đăng nhập lại bằng CLI chính thức. |
| Notebook Kaggle v1 dừng trước dev | Thiếu trường kernelspec trong notebook. | Bổ sung tên kernel Python và metadata, kiểm tra notebook bằng nbformat. Lượt này chưa chấm test. |
| Kaggle hiển thị QUEUED | Đang chờ tài nguyên. | V2 đã hoàn tất. Đối soát bằng `python -m tools.import_evidence`, không chạy lại tập test. |
| Ảnh tổng hợp số 15 | Dễ nhầm số 0 và chữ O. Qwen FP16 trả `EFO` thay vì `EF0`. | Giữ điểm gốc 39/40, yêu cầu kiểm tra mã trước khi tra. |
| Camera không quét được mã nhỏ | Mã cũ co xuống 135 px, 12/18 mẫu đọc được ở kích thước này và 0/18 khi làm mờ nhẹ trong mô phỏng. | Mỗi ô có 4 px trên cửa sổ và 8 px khi phóng to. Thử mặt nạ khác nếu OpenCV chưa đọc đúng địa chỉ. Mô phỏng lại đạt 18/18 cả khi làm mờ nhẹ. |
| Tệp QR đúng nhưng cửa sổ trống | Khi đổi chiều cao cửa sổ, WPF có thể vẫn giữ kích thước khung lúc thu gọn. Thay đổi kích thước lần nữa làm mã xuất hiện. | Tính lại kích thước khung trước khi đổi chiều cao cửa sổ. Kiểm thử đọc QR từ ảnh render ban đầu, lúc thu hẹp và sau khi ngắt. |
| Bật web nhưng không mở được từ ngoài | Có lần Cloudflare trả 530. QUIC không kết nối được, HTTP/2 không xác minh được chứng chỉ. | Chỉ hiện link sau khi đường công khai trả mã kiểm tra của đúng phiên. Nếu có sẵn Microsoft Dev Tunnels, thử đường tạm riêng cho khách. Giữ xác thực TLS và quyền đường Microsoft riêng tư. |
| Link mở từ tin nhắn trắng trang | Trình nhắn tin có thể thêm tham số trước dấu `#`, trình quét có thể bỏ mã phía sau. | Chấp nhận tham số ở trang gốc, không dùng tham số thay mã mời. Cho dán link đúng máy chủ và thử lại sau gián đoạn mạng. |
| Trình duyệt điện thoại nhấn gửi không có phản hồi | Mô phỏng trình duyệt thiếu `Array.at`, hộp thoại mới hoặc quyền thay đổi lịch sử. | Dùng cách lấy phần tử cuối tương thích, hỗ trợ hộp thoại dự phòng, điều chỉnh theo vùng nhìn khi bàn phím mở. |
| Lần đầu chưa tải được Cloudflare | Các phản hồi HTTP lỗi khi tải bộ kết nối có thể khiến quá trình dừng trước khi thử đường khác. | Đã kiểm thử HTTP 503 với Microsoft dự phòng. Nếu tệp sai mã băm thì dừng xác minh, không chạy tệp này. |
| LM Studio chỉ có Qwen bản Thinking | Điều kiện trước khi tải từng nhận cả bản không phù hợp với trình chọn mô hình. | Dùng chung tiêu chí chọn bản Instruct. Đã kiểm thử tình huống chỉ có bản Thinking mà không làm thay đổi mô hình có sẵn. |
| Có hai bản Qwen trong RAM | Phiên khởi động bị ngắt có thể để lại Qwen với định danh tạm. | Kiểm tra đúng khóa mô hình, hỗ trợ ảnh, máy cục bộ và trạng thái rảnh trước khi dùng lại. Không tự dỡ mô hình của phiên khác. |
| Không hiện liên kết online ngay | CLI có thể đệm dòng thông báo. | Kiểm tra số phiên từ dịch vụ trước khi in địa chỉ. Chưa đăng nhập thì xác thực bằng `devtunnel user login -d`. Khách chưa xác thực được chuyển đến trang đăng nhập. |
| Trang cũ không còn xác nhận hoặc chuyển bước được | Lượt đã quá hạn, bị loại khỏi RAM hoặc máy chủ vừa khởi động lại. | Gửi lại câu hỏi hoặc ảnh. Hệ thống không nối bước vào mã của lượt khác. |

Nếu phải báo lỗi, ghi phương thức chạy, cổng, tên mô hình và thông báo đã loại thông tin cá nhân. Giữ khóa, mã đăng nhập, URL đăng nhập và ảnh riêng tư ngoài ticket.
