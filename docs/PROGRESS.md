# Checkpoint 14/12/2026

Nhánh feature/phase1, [PR nháp số 1](https://github.com/AimoneyVn/AI-Constuction-OS/pull/1). Chưa đủ điều kiện bàn giao V1.0. Chưa triển khai giai đoạn 2.

- Nền bf949fd đạt 44 kiểm thử theo lệnh CI. Dùng discover -s tests vì test_quantity_reductions dùng import từ thư mục tests.
- Tích hợp e06ce45 đạt 68 kiểm thử và Chromium cục bộ. [CI push](https://github.com/AimoneyVn/AI-Constuction-OS/actions/runs/49341962643) đạt. Bộ API đọc lại DOCX, XLSX, PDF và kiểm tra phân quyền, hai dự án, hoàn tác, nghiệm thu một phần và thanh toán nhiều đợt.
- Lần chạy Docker đầu thiếu quyền đọc mã nguồn. Sau khi cấp quyền đọc trong ảnh, Compose chạy bằng UID 10001 và GET /api trả danh sách rỗng trên volume mới.
- Bắt đầu phiên kế tiếp bằng kiểm tra CI mới nhất của PR, sau đó bổ sung quản trị thành viên qua giao diện. Tiếp theo lưu chứng từ nguồn có phiên bản, liên kết từng lần nghiệm thu và đối chiếu sổ dữ liệu v0.2. Xem TASK_BOARD.md.
- Chỉ sử dụng dữ liệu giả lập. Chưa có đánh giá bảo mật độc lập hoặc xác nhận bàn giao của người có thẩm quyền.
- Đã thêm giới hạn ID dự án qua OS_USERS, thông tin công trình, hạng mục, nhà thầu, gói việc và các trường nhật ký thực tế.
- Kiểm thử mới nhất tại máy phát triển đạt 69/69 và Chromium, gồm kiểm soát danh sách, chi tiết, lịch sử, ZIP, sửa lịch và ghi nhận theo dự án.
- Đã kiểm tra 70/70 và Chromium sau khi thêm tiêu đề tùy chỉnh, xem trước PDF và biên bản dự thảo riêng từng phiếu. Đổi lịch giữ tham chiếu yêu cầu và không tự điền kết luận. Mẫu mới chỉ cho đổi tiêu đề.
