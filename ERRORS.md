# Sổ xử lý sự cố

| Hiện tượng | Nguyên nhân hoặc bằng chứng | Cách xử lý và kết quả |
| --- | --- | --- |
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
| Kaggle hiển thị QUEUED | Đang chờ tài nguyên. | Kiểm tra trạng thái của đúng notebook. Không gửi thêm một lượt test khác trong lúc chờ. |
| Không hiện liên kết online ngay | CLI có thể đệm dòng thông báo. | Kiểm tra số phiên từ dịch vụ trước khi in địa chỉ. Chưa đăng nhập thì xác thực bằng `devtunnel user login -d`. Khách chưa xác thực được chuyển đến trang đăng nhập. |
| Trang cũ không còn xác nhận hoặc chuyển bước được | Lượt đã quá hạn, bị loại khỏi RAM hoặc máy chủ vừa khởi động lại. | Gửi lại câu hỏi hoặc ảnh. Hệ thống không nối bước vào mã của lượt khác. |

Nếu phải báo lỗi, ghi phương thức chạy, cổng, tên mô hình và thông báo đã loại thông tin cá nhân. Giữ khóa, mã đăng nhập, URL đăng nhập và ảnh riêng tư ngoài ticket.
