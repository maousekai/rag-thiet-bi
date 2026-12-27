# Làm việc trong dự án

Đọc PROGRESS.md và ASSUMPTIONS.md trước khi sửa. Tra ERRORS.md nếu lỗi lặp lại. Viết giải thích và chú thích bằng tiếng Việt.

- Khi sửa dữ liệu, đối chiếu ảnh trang PDF với văn bản. Giữ số trang tính từ 1 trong tệp và mã băm bản nguồn. Mỗi model chỉ dùng được với sách đã kiểm chứng.
- Khi sửa câu trả lời, đọc docs/adr/0001-an-toan.md. Tạo ca kiểm thử tái hiện rồi chạy python -m pytest -q. Kiểm tra qua giao diện công khai của hệ thống.
- Khi sửa truy xuất, chỉ dùng tập dev. Giữ nguyên đề, ngưỡng và tập test sau khi khóa. Báo kết quả chưa đo bằng NOT_RUN và lý do.
- Chỉ đưa mã nguồn, dữ liệu đã xử lý và ảnh tổng hợp vào bộ chạy Kaggle riêng tư. Giữ tài khoản, khóa, ảnh người dùng, PDF và trọng số ngoài Git và gói nộp.
- Chỉ đọc bằng GitHub connector. Nếu người dùng yêu cầu ghi GitHub, dùng xác thực cá nhân, giữ nguyên danh tính Git. Hỏi trước khi dùng ứng dụng có huy hiệu.

## Agent skills

### Issue tracker

Ghi từng việc trong Markdown cục bộ theo docs/agents/issue-tracker.md.

### Triage labels

Phân loại việc theo năm trạng thái ở docs/agents/triage-labels.md.

### Domain docs

Dùng chung một bảng thuật ngữ và sổ quyết định, xem docs/agents/domain.md.
