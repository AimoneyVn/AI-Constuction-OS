# Kiến trúc bản thử

FastAPI trong src/server.py phục vụ frontend/app.html và API cùng nguồn. GET /api liệt kê dự án, POST /api nhập XLSX dạng base64 và văn bản hợp đồng. GET /api/{id} đọc phiên bản mới nhất. POST /api/{id}/plan thay lịch dự kiến. POST /api/{id} thêm một sự kiện. GET /api/{id}/zip tạo gói mới trong thư mục tạm. Xem /docs để tra cứu schema.

src/store.py tạo bảng project_snapshots trong SQLite riêng của web. Mỗi lần ghi dùng BEGIN IMMEDIATE, đọc lại phiên bản mới nhất, kiểm tra toàn bộ chuỗi sự kiện rồi thêm phiên bản. Trigger chặn sửa và xóa. Chi phí lưu toàn bộ ảnh chụp tăng nhanh. SQLite web tự nâng cấp kho snapshot lên user_version 1. Sổ SQL V0.2 dùng số nguyên theo thang đo, độc lập với kho web dùng Decimal. Không đồng bộ hai kho và không chạy tập lệnh schema SQL trên site.db.

Hợp đồng giữ văn bản và mã băm. Excel giữ mã băm tệp và dòng đã chuẩn hóa theo mã công việc. Bản nháp dùng thứ tự nhập cho tới khi người dùng đổi lịch. Quy tắc proposals không thay đổi kế hoạch. Nhật ký và chứng từ thực tế chỉ đến từ sự kiện nhập tay.

final_account dùng Decimal. Mỗi mã và vị trí phải thỏa phân bổ ≤ đủ điều kiện ≤ nghiệm thu ≤ thực hiện. Theo DATA_V02, ứng dụng web giới hạn tổng đủ điều kiện theo khối lượng hợp đồng đã điều chỉnh. Khối lượng thực hiện và nghiệm thu vượt hợp đồng vẫn được bảo toàn. Hàm summarize mặc định giữ quy tắc cũ cho mã thư viện gọi trực tiếp. Mỗi tham chiếu là một dòng chứng từ duy nhất trong loại, mã và vị trí. Phát sinh dùng đơn giá gốc. Người nhập đối chiếu phê duyệt bên ngoài. Hệ thống chưa xác thực nội dung nguồn.

## Chứng từ, AI và quyết toán

Bảng source_files lưu byte gốc theo dự án và SHA-256 trong cùng giao dịch với phiên bản. Mỗi sự kiện chỉ chứa siêu dữ liệu tệp. GET /api/{id}/files/{digest} kiểm tra phạm vi dự án, liên kết tệp và mã băm. Tệp ZIP gồm bản gốc trong sources, dữ liệu JSON, bộ dự thảo và sổ công trình. Không mở tệp lạ từ nguồn chưa tin cậy.

POST /api/{id}/ai gọi Ollama trên loopback trước khi khóa ghi. Danh sách mã và văn bản hợp đồng cố định trong dự án. Chỉ lưu gợi ý khi trích dẫn khớp từng dòng, thứ tự là hoán vị đủ mã và mọi quan hệ phụ thuộc hướng về mã đứng trước. Các bước đối chiếu không đánh giá được tính đúng đắn chuyên môn của đề xuất.

POST /api/{id}/adjustments lưu điều chỉnh có chứng từ. Số dư bằng tổng giá trị đủ điều kiện cộng các khoản điều chỉnh có dấu trừ đi giá trị đã phân bổ. Số âm là kết quả cần đối chiếu. Ứng dụng không phát lệnh chi hoặc tự tính tỷ lệ thuế.

## API Alpha

OpenAPI tại `/openapi.json`, giao diện tương tác tại `/docs`. Mọi POST dùng JSON. Mặc định chỉ lắng nghe localhost khi chạy trực tiếp. Khi cấu hình OS_USERS, dùng Basic Auth cục bộ. GET /session trả actor, can_edit, can_create. Vai trò viewer chỉ đọc. ID nằm ngoài danh sách được cấp trả 404. Người dùng có giới hạn ID không thể tạo dự án.

| Phương thức và đường dẫn | Hành vi |
|---|---|
| POST /api hoặc /api/demo | Nhập dự án hoặc tạo một bộ DEMO riêng. Header Idempotency-Key tùy chọn có phạm vi theo người nhập. Dùng lại khi thử lại cùng yêu cầu. Nếu đổi đầu vào phải đổi khóa. |
| POST /api/{id}/profile | Lưu tên, công trình, hạng mục, nhà thầu và gói dưới dạng phiên bản mới. Không thay tệp BOQ hoặc điều khoản gốc. |
| POST /api/{id}/checklist | Nhận code, zone, required. Danh mục cần đối chiếu do người dùng chỉ định. Mỗi sự kiện mới cập nhật danh sách thiếu. |
| POST /api/{id} | Thêm sự kiện có ref. Với nghiệm thu che khuất gửi concealed=true, review_ref, confirmed=true và attachment gồm name và content base64. |
| GET /api/{id}/revisions | Liệt kê mã phiên bản, người nhập, thao tác và giờ UTC. Bản ghi cũ có thể thiếu tên thao tác. |
| GET /api/{id}/zip?revision=N | Tạo lại hồ sơ từ phiên bản N thuộc đúng dự án. Nội dung ký bên ngoài chỉ được lưu dưới dạng tệp nguồn. |

Lỗi 400 cho sai nghiệp vụ, 401 yêu cầu đăng nhập, 403 từ chối thao tác, 413 quá lớn, 422 sai cấu trúc và 503 cấu hình hoặc SQLite. Nhật ký máy chủ ghi loại thao tác và mã trạng thái, không ghi nội dung tệp hoặc mật khẩu. Vòng đời một lần ghi mới gồm kiểm tra quyền, mở giao dịch, đọc phiên bản gần nhất, kiểm tra điều kiện, lưu tệp cùng bản ghi rồi commit. Lỗi hoàn tác cả giao dịch.
