# AI Construction OS VN
Public prototype. Synthetic data only. See docs/MASTER_SPEC.md and docs/ROADMAP.md. Run `python -m unittest discover -s tests`. Module scaffolds are not production features.

## Chạy bản thử giai đoạn 1

Dùng Docker Compose v2 trong thư mục gốc. Chạy `docker compose up --build -d`, mở http://127.0.0.1:8765 rồi dừng bằng `docker compose down`. Volume site-data giữ lịch sử. Chỉ chạy cục bộ với dữ liệu giả lập. Không đưa cổng này lên Internet.

Nếu dùng Python 3.12 trên Ubuntu, cài fonts-dejavu-core, tạo môi trường ảo rồi chạy các lệnh sau. Dừng Docker trước để giải phóng cổng 8765.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-phase1.txt
python -m unittest discover -s tests -v
python -m pip install playwright
python -m playwright install --with-deps chromium
python tests/browser.py
python -m src.server
```

Trên hệ điều hành khác, đặt DOSSIER_FONT tới tệp DejaVuSans.ttf. OS_DB mặc định là site.db. Mặc định một người dùng cục bộ có quyền nhập liệu. Có thể cấp OS_USERS qua môi trường của tiến trình Python dưới dạng đối tượng JSON ánh xạ tên tài khoản tới mảng gồm vai trò editor hoặc viewer và mật khẩu riêng. Không đưa bí mật vào Git. Compose chuyển tiếp OS_USERS từ máy chủ. Phần tử thứ ba tùy chọn của mảng là danh sách ID dự án dạng số. Khi có danh sách, tài khoản chỉ truy cập các dự án được liệt kê và không thể tạo dự án. Khi bỏ phần tử này, quyền áp dụng cho mọi dự án. Basic Auth chỉ phù hợp với bản thử cục bộ.

## Thử một vòng nghiệp vụ

1. Tải mẫu ở [demo.xlsx](http://127.0.0.1:8765/demo.xlsx). Dùng trang tính đang chọn với hàng đầu gồm Mã, Tên công việc, ĐVT, Khối lượng, Đơn giá. Nhập số trực tiếp. Không dùng công thức.
2. Đặt tên dự án thử, nhập văn bản giả lập “Thanh toán theo đợt. Nghiệm thu theo khu vực.”, chọn Excel, ngày bắt đầu và thời lượng. Xem trích dẫn trong Dự toán. Gợi ý dựa vào từ khóa. Trong Tiến độ, chỉnh thứ tự, thời lượng và kiểm tra Gantt cùng mẫu nhật ký trống.
3. Trong Ghi nhận, chọn BT01 và cùng một vị trí cho một chuỗi thử. Nhập ngày, mã dòng chứng từ riêng, khối lượng và chi tiết thực tế của bộ dữ liệu thử. Dùng dấu chấm thập phân. Ghi vật liệu, thí nghiệm, phiếu yêu cầu và phiên bản hoàn công nếu có tài liệu tương ứng. Kiểm tra Chất lượng.
4. Để thử đối chiếu, dùng bộ số liệu giả lập trong tests/test_server.py. Thực hiện 5, nghiệm thu 3, xác nhận đủ điều kiện 2.5, phân bổ 1 và 1.5 trong hai đợt. Chỉ đánh dấu đã kiểm tra khi có xác nhận nguồn tương ứng. Thanh toán vượt 2.5 phải bị từ chối. Quyết toán là giá trị dự thảo trước thuế và giữ lại.
5. Tải ZIP và mở ba tệp dự thảo cùng project.json. Dùng GET /api/{id}/history để đối chiếu các phiên bản. Không dùng bản thử để ký hoặc chi tiền.

Xem [trạng thái](docs/PROGRESS.md) và [kiến trúc](docs/ARCHITECTURE.md).
Trong Chất lượng, sửa hai tiêu đề biểu mẫu, lưu và chọn Xem trước PDF. Mỗi phiếu yêu cầu tạo thêm một biên bản dự thảo theo vị trí. Ngày nghiệm thu, kết luận và khối lượng được nghiệm thu vẫn để trống để người có thẩm quyền kiểm tra.
