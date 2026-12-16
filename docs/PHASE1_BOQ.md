# Dự toán Excel

Dùng read_xlsx(path, sheet=..., header_row=..., mapping=..., with_source=True). Dòng và cột bắt đầu tại 1. Thứ tự cột tùy chọn trong giao diện, hỗ trợ tiêu đề Việt và Anh. Chọn đúng một trang cho mỗi lần nhập. Không dùng công thức. Văn bản mã được chuẩn hóa NFC, phát hiện trùng bằng NFKC và casefold. Đơn vị phải có ký tự chữ hoặc ký hiệu phần trăm, phần nghìn. Chưa có quy đổi đơn vị tự động.

Giá trị số lấy từ XML của tệp bằng bộ đọc OpenPyXL 3.1.5. Kiểm thử lại khi đổi phiên bản vì có dùng thành phần nội bộ. Không thể khôi phục chữ số đã bị Excel làm tròn trước khi lưu. Nên dùng ô văn bản cho số cần giữ nguyên nhiều chữ số và mã có số 0 đầu. Giới hạn web gồm 500 mã, tối đa 250.000 ô vật lý trên trang, 16 MB giải nén và 6 MB cho cả JSON. Kiểm tra test_boq_integrity.py, test_mapping.py và test_alpha.py.
