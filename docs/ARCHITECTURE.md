# Kiến trúc bản thử

FastAPI trong src/server.py phục vụ frontend/app.html và API cùng nguồn. GET /api liệt kê dự án, POST /api nhập XLSX dạng base64 và văn bản hợp đồng. GET /api/{id} đọc phiên bản mới nhất. POST /api/{id}/plan thay lịch dự kiến. POST /api/{id} thêm một sự kiện. GET /api/{id}/zip tạo gói mới trong thư mục tạm. Xem /docs để tra cứu schema.

src/store.py tạo bảng project_snapshots trong SQLite riêng của web. Mỗi lần ghi dùng BEGIN IMMEDIATE, đọc lại phiên bản mới nhất, kiểm tra toàn bộ chuỗi sự kiện rồi thêm phiên bản. Trigger chặn sửa và xóa. Chi phí lưu toàn bộ ảnh chụp tăng nhanh. Các bảng SQL v0.2 và ledger cũ chưa đồng bộ với kho web.

Hợp đồng giữ văn bản và mã băm. Excel giữ mã băm tệp và dòng đã chuẩn hóa theo mã công việc. Bản nháp dùng thứ tự nhập cho tới khi người dùng đổi lịch. Quy tắc proposals không thay đổi kế hoạch. Nhật ký và chứng từ thực tế chỉ đến từ sự kiện nhập tay.

final_account dùng Decimal. Mỗi mã và vị trí phải thỏa phân bổ ≤ đủ điều kiện ≤ nghiệm thu ≤ thực hiện. Tổng thực hiện không vượt hợp đồng đã điều chỉnh. Mỗi tham chiếu là một dòng chứng từ duy nhất trong loại, mã và vị trí. Phát sinh dùng đơn giá gốc. Người nhập đối chiếu phê duyệt bên ngoài. Hệ thống chưa xác thực nội dung nguồn.

## Chứng từ, AI và quyết toán

Bảng source_files lưu byte gốc theo dự án và SHA-256 trong cùng giao dịch với phiên bản. Mỗi sự kiện chỉ chứa siêu dữ liệu tệp. GET /api/{id}/files/{digest} kiểm tra phạm vi dự án, liên kết tệp và mã băm. Tệp ZIP gồm bản gốc trong sources, dữ liệu JSON, bộ dự thảo và sổ công trình. Không mở tệp lạ từ nguồn chưa tin cậy.

POST /api/{id}/ai gọi Ollama trên loopback trước khi khóa ghi. Danh sách mã và văn bản hợp đồng cố định trong dự án. Chỉ lưu gợi ý khi trích dẫn khớp từng dòng, thứ tự là hoán vị đủ mã và mọi quan hệ phụ thuộc hướng về mã đứng trước. Các bước đối chiếu không đánh giá được tính đúng đắn chuyên môn của đề xuất.

POST /api/{id}/adjustments lưu điều chỉnh có chứng từ. Số dư bằng tổng giá trị đủ điều kiện cộng các khoản điều chỉnh có dấu trừ đi giá trị đã phân bổ. Số âm là kết quả cần đối chiếu. Ứng dụng không phát lệnh chi hoặc tự tính tỷ lệ thuế.
