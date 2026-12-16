# Ứng viên Alpha Giai đoạn 1

Bản kiểm thử nội bộ, chỉ dùng dữ liệu giả lập. Chưa phát hành, chưa được phép dùng để phê duyệt hoặc thanh toán.

## Thay đổi sau 5d13732

- Kiểm tra mã và số Excel, giới hạn theo bước đủ điều kiện của V0.2, nâng cấp và khôi phục SQLite.
- Chỉnh sửa thông tin dự án theo quyền, kiểm tra hồ sơ thiếu, lưu bằng chứng việc che khuất, tải hồ sơ theo phiên bản.
- Thêm bộ DEMO hai khu vực, hai kỳ, tích hợp các trường dự án trong Word, Excel và PDF.
- Kiểm thử khởi động lại và kiểm tra tài khoản chỉ xem. Hỗ trợ cài với Python 3.12 trên Windows hoặc Docker Compose.

## Kiểm tra trước khi bàn giao

1. Mở artifact alpha-candidate từ workflow push của đúng commit. Giải nén artifact, so SHA-256 của ZIP bên trong với tệp .sha256 bằng Get-FileHash hoặc sha256sum. Giải nén ZIP vào thư mục riêng. manifest.json chứa SHA Git và danh sách mã băm. Mỗi lần tạo lại DEMO có thể khác thời gian của tệp Excel.
2. Làm theo WINDOWS.md hoặc README.md. Tạo DEMO, xem Dự toán, Tiến độ, Ghi nhận, Chất lượng, Quyết toán, Phiên bản. Đối chiếu số dư 650.000 VND. Kiểm tra từng nguồn, mở cả hai bộ Word/PDF và bảng Excel.
3. Dừng và mở lại. Kiểm tra lịch sử và sao lưu sang đường dẫn mới. Giữ cơ sở dữ liệu cũ để quay lui. Không dùng trực tiếp CSDL đã nâng cấp với ứng dụng cũ.
4. Người có thẩm quyền ghi quyết định lên PR sau khi đối chiếu phạm vi và bằng chứng. Không tự động hợp nhất, tạo tag, phát hành hoặc chuyển giai đoạn.

## Giới hạn

Mỗi dự án giữ một BOQ và văn bản hợp đồng cố định, một bộ thông tin công trình và gói việc. Lịch tuần tự cho từng mã, thực hiện và nghiệm thu theo nhiều vị trí. Không có chữ ký số, kiểm tra pháp lý, xác thực nội dung tệp hoặc tự động phân loại công việc che khuất. Phần mẫu cho phép đổi tiêu đề và điền trường dự án, không phải trình thiết kế trang. Lưu ảnh chụp toàn dự án có thể tăng dung lượng nhanh. Dùng trên máy cá nhân, không triển khai công khai. AI cục bộ là tùy chọn và có thể sai. Bản kiểm tra bí mật dùng mẫu nhận diện phổ biến, chưa có kiểm toán bảo mật độc lập.
