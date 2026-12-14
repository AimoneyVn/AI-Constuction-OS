# Kiến trúc bản thử

FastAPI trong src/server.py phục vụ frontend/app.html và API cùng nguồn. GET /api liệt kê dự án, POST /api nhập XLSX dạng base64 và văn bản hợp đồng. GET /api/{id} đọc phiên bản mới nhất. POST /api/{id}/plan thay lịch dự kiến. POST /api/{id} thêm một sự kiện. GET /api/{id}/zip tạo gói mới trong thư mục tạm. Xem /docs để tra cứu schema.

src/store.py tạo bảng project_snapshots trong SQLite riêng của web. Mỗi lần ghi dùng BEGIN IMMEDIATE, đọc lại phiên bản mới nhất, kiểm tra toàn bộ chuỗi sự kiện rồi thêm phiên bản. Trigger chặn sửa và xóa. Chi phí lưu toàn bộ ảnh chụp tăng nhanh. Các bảng SQL v0.2 và ledger cũ chưa đồng bộ với kho web.

Hợp đồng giữ văn bản và mã băm. Excel giữ mã băm tệp và dòng đã chuẩn hóa theo mã công việc. Bản nháp dùng thứ tự nhập cho tới khi người dùng đổi lịch. Quy tắc proposals không thay đổi kế hoạch. Nhật ký và chứng từ thực tế chỉ đến từ sự kiện nhập tay.

final_account dùng Decimal. Mỗi mã và vị trí phải thỏa phân bổ ≤ đủ điều kiện ≤ nghiệm thu ≤ thực hiện. Tổng thực hiện không vượt hợp đồng đã điều chỉnh. Mỗi tham chiếu là một dòng chứng từ duy nhất trong loại, mã và vị trí. Phát sinh dùng đơn giá gốc. Người nhập đối chiếu phê duyệt bên ngoài. Hệ thống chưa xác thực nội dung nguồn.
