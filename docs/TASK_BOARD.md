Trạng thái hiện tại theo [ma trận kiểm chứng](PHASE1_MATRIX.md). Bảng dưới đây là mốc trước đợt tích hợp Alpha.

# Bảng công việc giai đoạn 1

| Vai trò | Kết quả đã kiểm tra | Việc còn lại |
|---|---|---|
| 01, 02 | API, SQLite, lịch sử và ghi đồng thời | Hợp nhất mô hình v0.2, quản trị thành viên và nhiều gói việc trên giao diện |
| 03, 04 | Excel ánh xạ theo trang, dòng nguồn, Ollama cục bộ, Gantt chỉnh được | Nhiều nhánh tiến độ, kiểm định chất lượng AI trên hợp đồng dài |
| 05–07 | Nhật ký, tham chiếu vật liệu, thí nghiệm, yêu cầu, phiên bản bản vẽ, tệp gốc | Kiểm tra chữ ký, quy trình sửa sai |
| 08 | Đối chiếu theo vị trí, nhiều đợt, phát sinh và điều chỉnh giá trị | Đơn giá phát sinh riêng, phân bổ điều chỉnh theo mã |
| 09, 10 | Giao diện Việt, xuất hàng loạt dự thảo trong ZIP | Mẫu bố cục tùy chỉnh, xuất riêng từng tệp |
| 11, 12 | Unittest, Chromium, Docker, GitHub Actions | Kiểm định bảo mật độc lập, thử phục hồi dữ liệu, nghiệm thu người dùng |

## Checkpoint integration/excel-vn từ 0fa2079
- Nền 139 test. Sau tích hợp 174 test, Chromium browser và pilot100, mypy đạt trên Linux.
- Đã đối chiếu f589391 và 85a0c07, tiếp nhận kiểm thử định danh, kiểm tra BOQ và chẩn đoán bản nháp. Review f9b3ecb dành riêng cho phiên bản cũ.
- Excel.cmd dùng COM + API, chỉ sửa thông tin dự án, kiểm soát phiên bản với web. Xem scripts/offline/HUONG-DAN.txt.
- Tiếp theo thử COM trên Windows 10/11 có Excel x64, kiểm tra xung đột hai cửa sổ và in A4. Kiểm tra CI đúng SHA trước khi dùng.
- Còn mở liên thông sổ V0.2 với snapshot, nhập nhiều tệp DOC/PDF và chứng từ thực tế, nhiều gói, mẫu tùy chỉnh và bộ lọc, kiểm định bảo mật, kiểm thử Ollama thật, nghiệm thu chuyên môn. Chỉ dùng DEMO. Chưa phát hành.

## Rà soát và xuất nhóm trên web
- 175 kiểm thử đạt trên Linux. Chromium pilot100 tìm CV05, chọn CV050–CV059, tải một ZIP, đọc lại 20 trang PDF và Word. Chặn trùng, ngoài phạm vi và phiên bản cũ.
- Chỉ xuất mẫu kế hoạch. Tiếp theo kiểm chứng thời gian với người lập hồ sơ, thử lọc nhiều đợt thực tế và kiểm tra Excel desktop. Chưa có số đo năng suất thực địa.
- Tích hợp 965e7c8 bảo vệ phiên bản bản vẽ và 660c48b xuất bảng kiểm tra trường trống của các dự thảo đã chọn.

## Xuất theo từng phiếu yêu cầu
- Thêm lựa chọn phiếu theo mã, vị trí và kỳ. Mỗi phiếu giữ tham chiếu và khối lượng yêu cầu riêng. API đối chiếu phiên bản, xuất Word, PDF, bảng kiểm và danh sách nguồn.
- Nền 179, sau thay đổi 180 kiểm thử đạt. Chromium đã chọn riêng DEMO B, kiểm tra Word, đổi kỳ và kiểm tra bỏ chọn. Kiểm thử PDF tách hai phiếu cùng mã.
- Tiếp theo cần đối chiếu biểu mẫu thực tế, chạy Excel COM trên máy có Office và hoàn thiện liên thông sổ V0.2. Chưa nghiệm thu chính thức.

## Excel V52 • dự toán đến đề xuất nghiệm thu
- LapDanhMuc.exe đọc nhiều sheet BOQ, đề xuất gộp/tách, phân loại 14 nhóm từ ví dụ tổng hợp, bổ sung Ollama có kiểm tra nguồn. Mẫu cá nhân giữ riêng, không đưa lên GitHub.
- Bản mới mặc định Chờ. Kiểm tra nguồn tại Du_toan, N:R trong danh mục. In từng loại tối đa 10 việc/lượt. Xem scripts/offline/HUONG-DAN.txt.
- Kiểm tra cục bộ 100 mã và 2 sheet có gộp, tách, khác tầng. Đã tính lại trên LibreOffice và đối chiếu ba cặp phiếu/biên bản. Cần thử Excel thật, BOQ thực tế, mô hình Ollama thật, phản biện trình tự và nhóm bởi kỹ sư. Chưa phát hành.
- CI Windows 50033707001: kiểm tra DOCX nhận tệp ngoài dự kiến (BadZipFile). Kiểm thử mới khớp URL theo mã và loại đã chọn trước khi đọc nội dung. Giữ nguyên phép kiểm tra mã và tài liệu nguồn.
