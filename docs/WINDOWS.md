# Chạy bản thử trên Windows

Chỉ dùng dữ liệu giả lập trên máy cá nhân. Chế độ native đã chạy trên Windows CI. Chế độ Docker Compose được kiểm tra trên Linux. Không chạy cả hai cùng lúc vì cùng cổng và dùng hai kho dữ liệu riêng.

## Python trực tiếp trên Windows

Cài Python 3.12 và chọn thêm Python vào PATH. Giải nén toàn bộ gói vào thư mục riêng có quyền ghi, dùng NTFS. Trong Command Prompt tại thư mục chứa các tệp BAT, chạy lần lượt.

```bat
setup.bat native
start.bat native
```

Giữ cửa sổ này mở, truy cập http://127.0.0.1:8765 và chọn **Tạo dự án mẫu**. Trong một cửa sổ Command Prompt thứ hai tại cùng thư mục chạy `stop.bat native`. Chờ lệnh kết thúc trước khi khởi động lại. Nếu máy đã tắt đột ngột, kiểm tra tiến trình và cổng trước khi đổi tên tệp đánh dấu `private_data/native.running` còn sót. Không đổi tên cơ sở dữ liệu đang mở.

Ứng dụng dùng `private_data/site.db`, phông Arial hệ thống và biến môi trường hiện hành. Chế độ native không đọc .env. Muốn giới hạn truy cập, cấu hình OS_USERS trong môi trường Windows trước khi chạy. Dùng tệp đích mới cho mỗi lần sao lưu hoặc phục hồi.

```bat
mkdir "%USERPROFILE%\ConstructionBackups"
.venv\Scripts\python.exe -m src.backup backup private_data\site.db "%USERPROFILE%\ConstructionBackups\demo-01.db"
.venv\Scripts\python.exe -m src.backup restore "%USERPROFILE%\ConstructionBackups\demo-01.db" private_data\restored-01.db
set "OS_DB=%CD%\private_data\restored-01.db"
start.bat native
```

Kiểm tra tên, phiên bản và tệp nguồn. Sau khi dừng, dùng `set "OS_DB="` để quay lại kho mặc định. Không chép đè tệp gốc.

## Docker Desktop

1. Cài Docker Desktop có Compose v2, chọn Linux containers và đợi Docker báo sẵn sàng. Cần Internet khi tải ảnh và thư viện. Dùng Windows PowerShell 5.1 có sẵn và mở Command Prompt tại thư mục chứa `compose.yaml`.
2. Chạy `setup.bat`. Lệnh tạo `.env` từ `.env.example` nếu chưa có, kiểm tra cấu hình và xây dựng ảnh. Chạy lại sau khi cập nhật mã. Không đổi tên thư mục dự án vì Compose mặc định đặt tên volume theo thư mục.
3. Chạy `start.bat`. Khi thông báo sẵn sàng, mở [ứng dụng](http://127.0.0.1:8765/). Tải bảng mẫu, chọn lại tệp vừa tải và nhập thông tin hợp đồng giả lập theo [README](../README.md).
4. Chạy `stop.bat` khi kết thúc. Khởi động lại, kiểm tra dự án còn trong danh sách. Tránh `docker compose down -v` vì tùy chọn này xóa volume.

## Quyền truy cập

Mặc định mọi người dùng trên máy có thể sửa dữ liệu qua địa chỉ loopback. Không chuyển tiếp cổng hoặc công khai dịch vụ. Để giới hạn quyền, sửa `.env` trước khi khởi động. Đặt `OS_USERS` thành đối tượng JSON trong dấu nháy đơn. Mỗi khóa là tên tài khoản, mỗi giá trị là mảng gồm vai trò `viewer` hoặc `editor`, mật khẩu riêng và danh sách ID dự án tùy chọn. Thiếu danh sách nghĩa là truy cập mọi dự án. Biến môi trường trong Command Prompt có ưu tiên cao hơn tệp. Chạy lại `start.bat` để áp dụng. Không chia sẻ `.env` hay kết quả in toàn bộ cấu hình Docker.

## Sao lưu và kiểm tra bản sao

Sau khi chạy ứng dụng lần đầu, dừng bằng `stop.bat`. Trong Command Prompt, tạo thư mục lưu bên ngoài repository rồi chạy các lệnh sau. Thay tên tệp đích mới cho mỗi lần. Cấp quyền chia sẻ thư mục cho Docker Desktop nếu được hỏi.

```bat
mkdir "%USERPROFILE%\ConstructionBackups"
docker compose -f compose.yaml run --rm --no-deps -v "%USERPROFILE%\ConstructionBackups:/backup" web python -m src.backup backup /data/site.db /backup/demo-01.db
docker compose -f compose.yaml run --rm --no-deps -v "%USERPROFILE%\ConstructionBackups:/backup" web python -m src.backup restore /backup/demo-01.db /backup/restored-01.db
```

Lệnh thứ hai phục hồi sang tệp mới trong thư mục sao lưu. Ứng dụng tiếp tục dùng `/data/site.db`. Bảo vệ bản sao như dữ liệu gốc.

## Chẩn đoán

- Nếu cổng bị chiếm, chạy `netstat -ano | findstr :8765` để xác định tiến trình và đóng ứng dụng đang dùng cổng nếu phù hợp.
- Nếu ứng dụng chưa sẵn sàng, chạy `docker compose -f compose.yaml ps` và `docker compose -f compose.yaml logs --tail 50 web`. Kiểm tra JSON trong `.env` nếu máy chủ trả lỗi 503.
- Nếu build lỗi TLS, kiểm tra cấu hình proxy và chứng chỉ của Docker Desktop với quản trị viên. Giữ xác minh TLS bật.
