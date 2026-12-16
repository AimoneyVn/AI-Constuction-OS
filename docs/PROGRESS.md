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

## Checkpoint 15/12/2026 · PR #1

- Nền 90ca731 đạt 70/70. Sau tích hợp đạt 95/95 và OS_TEST_AI=1 python tests/browser.py trên Chromium với Ollama 0.40.22 và qwen2.5:1.5b chạy trực tiếp trên CPU. Mẫu gồm hai công việc và một dòng hợp đồng. Mô hình ban đầu trả thiếu mã và bị từ chối. Đã ràng buộc schema theo mã BOQ và nguồn trích dẫn. Chất lượng lý do kỹ thuật cần người kiểm tra.
- Đã kiểm tra ánh xạ cột, tệp gốc, nhật ký, hồ sơ chất lượng, nghiệm thu một phần, xác nhận đủ điều kiện, hoàn công, phân bổ hai đợt, chặn chứng từ trùng, khoản giữ lại, đọc lại bản xuất. Đã tiếp nhận cải tiến toàn vẹn DOCX/XLSX từ nhánh fix/phase1-xlsx-integrity. Compose có AI mới kiểm tra cấu hình.
- Kiểm tra CI của đầu nhánh feature/phase1 khi tiếp tục. Ưu tiên quản trị thành viên, liên kết từng lần nghiệm thu với yêu cầu và bằng chứng, quy trình đính chính không mất lịch sử, hợp nhất sổ v0.2, thử khôi phục từ bản sao và đánh giá bảo mật. Còn thiếu bố cục mẫu tùy chỉnh và kiểm định độc lập. Chưa nghiệm thu V1.0.
- Bổ sung liên kết tùy chọn từ phiếu tới nghiệm thu, xác nhận đủ điều kiện và thanh toán theo từng dòng. Chặn phân bổ vượt một dòng có khối lượng và liên kết sai phạm vi. Đạt 96/96 và Chromium sau thay đổi. Tiếp theo kiểm tra các dòng chưa liên kết và đối chiếu theo quy trình của đơn vị sử dụng.

## Checkpoint Alpha sau 5d13732

- Xác minh Git, không có issue trả về, PR #1 ở trạng thái nháp. main tại bf949fd. Nhánh fix/phase1-xlsx-integrity tại 3c4daae đã có các kiểm thử tương ứng trên feature/phase1. Không hợp nhất nhánh chính.
- Nền 96/96. Sau nâng cấp V0.2, 120/120 trên Linux với lệnh python -m unittest discover -s tests -v. Ruff kiểm tra E9,F63,F7,F82, mypy kiểm tra thân hàm với --ignore-missing-imports --check-untyped-defs. Build Docker và GET /session đạt sau khi giải phóng bản tải kiểm thử Qwen tạm. Máy phát triển mới phải tải mô hình nếu dùng AI.
- OS_TEST_AI=1 python tests/browser.py đã chạy với Qwen cục bộ ở bb37c33 kèm bài thử DEMO và chỉnh dự án. Sau đó python tests/browser.py kiểm tra thêm khôi phục lịch sử ZIP và tài khoản chỉ xem. Mô hình thật không thuộc CI. [Windows và Linux tại 1655c44](https://github.com/AimoneyVn/AI-Constuction-OS/actions/runs/49467844163) đã chạy BAT native, Chromium và đóng gói. Hai kiểm thử bổ sung tại f7d5b4b xác minh sao chép sổ V0.2. Đã thử riêng lược đồ cũ và kho web lấy từ commit nền.
- Xem PHASE1_MATRIX.md và RELEASE_NOTES_ALPHA.md. Tra CI của đầu nhánh, so manifest với SHA và đối chiếu hồ sơ theo hướng dẫn. Cần người có thẩm quyền xác nhận trước khi phát hành. Chưa merge, chưa phát hành, không chuyển Giai đoạn 2.

## Checkpoint sau c58ab3b — nhập tệp và rà soát hồ sơ

- Nền Linux 121 test. Tích hợp đọc XLS BIFF8, truy xuất nguồn Excel, định dạng VND trên web, cuộn bảng, giữ nhóm nội dung PDF và nhập hợp đồng DOCX. 128 test đạt. Playwright Chromium đạt cả hai đường nhập XLS và XLSX, đối chiếu DOCX, ZIP, khởi động lại và quyền xem. Ruff, mypy và node tests/format_vnd.cjs đạt. Chạy theo README, có thể đặt OS_BROWSER_TEST_PORT khi cổng 8765 bận.
- Bản mẫu Word được tạo từ cùng văn bản trong src.demo. Thử nhập cặp DEMO.xlsx và DEMO.docx riêng. Nút tạo DEMO vẫn dùng bộ dữ liệu lịch sử giả lập cũ.
- Chưa định danh được bộ 10 tài liệu tham chiếu trong workspace hoặc tìm kiếm Drive. Không đưa tài liệu thật vào Git. Tiếp theo đối chiếu trường và mẫu biểu với bộ tài liệu trong môi trường riêng, kiểm tra dàn trang Word, kiểm tra trên máy Windows và xin nghiệm thu. Chưa phát hành hay chuyển Giai đoạn 2.

## Windows ngoại tuyến

Workflow Windows Offline dựng gói độc lập từ Python 3.12.10 nhúng x64 và các wheel trong scripts/offline/windows.txt. Chỉ máy đóng gói cần mạng. Chạy python scripts/offline/build.py dist sau khi cài pip 26.2.2 và requirements-phase1.txt. Xem scripts/offline/HUONG-DAN.txt. Kiểm tra kết quả job package của đúng SHA trước khi dùng. Bài thử tests/offline_windows.py chạy EXE hai lần, giới hạn PATH, chặn yêu cầu ngoài máy từ trang web và kiểm tra tệp gốc. Chưa gồm mô hình AI, chữ ký mã hay nghiệm thu thực địa.

## Kiểm tra 100 công việc — sau 46aa5d0

- python -m tests.pilot100 nhập XLSX và DOCX bằng Chromium, tải ZIP và đối chiếu SQLite qua API sau khi khởi động lại. Đã đối chiếu 100 mã, dòng nguồn, lượng, giá, 200 hồ sơ dự thảo và 100 ngày trống dữ liệu thực tế. Tổng giá trị BOQ giả lập 3.272.269.500 VND.
- Đã render và đo khung chữ PDF 310 trang của bộ tra cứu. Gồm 5 trang danh mục, 5 trang tiến độ, 200 trang phiếu và biên bản, 100 trang nhật ký. Không thấy khung chữ vượt trang hoặc chồng nhau trên 3 điểm mỗi chiều. Chưa kiểm chứng máy in hoặc phân trang Microsoft Word. Chỉ dùng thử, không có phê duyệt.
- Hướng dẫn trong README. Kịch bản CI tạo riêng PDF liên kết theo bố cục cố định DEMO-100. Dự án thông thường nhận Excel, biểu mẫu, các PDF in-a4 trong ZIP ứng dụng. Bước tiếp theo kiểm tra biểu mẫu với tài liệu nghiệp vụ và bản in thật.

## In từng mã và trộn thư

Giao diện có hai đường tải độc lập với ZIP tại /api/{pid}/form.xlsx và /mail-template.docx. Excel có hai trang In, DuLieu. B4 chọn mã và E4 chọn mẫu. Hướng dẫn tại templates/README.md. Đã đối chiếu 300 lựa chọn bằng Aspose.Cells với bộ DEMO, kiểm tra 13 trường Word bằng python-docx. Chưa có bản mẫu nghiệp vụ gốc để so hoặc thử bằng Microsoft Office trên máy người dùng.

## Hồ sơ tự động theo công việc

Mở panel Hồ sơ tự động sau nhập hoặc qua nút cùng tên, GET /api/{pid}/draft/{kind}.{ext} với code, source, version. Hỗ trợ minutes, request, diary với docx và pdf. Đợt yêu cầu tham chiếu đúng mã và vị trí, nhật ký lấy cùng mã và ngày kể cả ngoài tiến độ. Không sửa lịch sử hoặc tự xác nhận. Nếu thay đổi phiên bản thì tải lại dự án. 139 kiểm thử cục bộ đạt. Bài thử tests.pilot100 mở CV052, đọc riêng sáu tệp. Bài thử Windows kiểm tra thêm gói chạy độc lập. Cần đối chiếu biểu mẫu gốc trước khi dùng hồ sơ thật.
