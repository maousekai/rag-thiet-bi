# Tiến độ · 27/12/2026

- Đã đối chiếu bảng mã của 10 ấn bản tiếng Việt. Có 131 mã hoặc trạng thái, 152 bản ghi theo sách, 36 model, 29 thẻ triệu chứng và 278 đoạn văn.
- Đã kiểm tra ứng dụng chat trên Edge, màn hình máy tính và chiều rộng 375 px. Có ba mức xử lý, xác nhận ảnh, nguồn thu gọn, chế độ sáng tối, điều khiển chuyển động và lịch sử tùy chọn.
- Đã chạy LM Studio thật với Qwen3-VL-4B cùng BGE-M3 ONNX trên máy. Đã xác minh văn bản Samsung 4C trang 47, ảnh LG DE trang 31, cảnh báo, chuyển bước và truy cập Microsoft Dev Tunnels yêu cầu xác thực. Ollama được kiểm thử qua máy chủ mô phỏng. Chưa chạy Ollama thật.
- Kiểm thử chuẩn đạt 10/10. Đã kiểm tra 120 lượt trên 30 câu dev nội bộ bằng bản GGUF Q4 và BGE-M3 lượng tử hóa. D đúng 21/21 câu có đáp án, 9/9 câu thiếu nguồn, cảnh báo ở 7/7 câu nguy hiểm. Không dùng số này thay điểm test.
- Đã khóa mã chấm và dữ liệu trước phép đo test. Notebook riêng tư v2 đang chờ GPU trên Kaggle cho cấu hình FP16. Chưa công bố điểm test hoặc 40 ảnh. Xem [quy trình](docs/danh-gia.md).

Xem [việc phát hành](.scratch/phat-hanh/01-danh-gia.md), [biên bản rà soát](docs/danh-gia-ma.md) và [quy tắc bàn giao](AGENTS.md).
