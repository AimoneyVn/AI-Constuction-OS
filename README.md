# AI Construction OS VN
**Windows ngoại tuyến** · Tải gói ConstructionOS-Offline từ [Windows Offline](https://github.com/AimoneyVn/AI-Constuction-OS/actions/workflows/offline.yml), giải nén cả ZIP bên trong, mở OS/ConstructionOS.exe. [Hướng dẫn](scripts/offline/HUONG-DAN.txt). Gói mã nguồn và CHAY.bat vẫn cần mạng khi cài lần đầu.

Ứng viên Alpha chạy cục bộ với dữ liệu giả lập. [Hướng dẫn Windows](docs/WINDOWS.md) · [Giới hạn và hướng dẫn kiểm tra](docs/RELEASE_NOTES_ALPHA.md) · [Ma trận bằng chứng](docs/PHASE1_MATRIX.md).

**Dùng thử nhanh trên Windows** với Python 3.12. Giải nén toàn bộ ZIP, nhấp đúp **CHAY.bat**, chờ cài thư viện lần đầu và giữ cửa sổ mở. Nếu cần chạy thủ công, mở Command Prompt trong thư mục đã giải nén, chạy `setup.bat native` rồi `start.bat native`. Mở http://127.0.0.1:8765 và chọn **Tạo dự án mẫu**. Dùng cửa sổ thứ hai để chạy `stop.bat native`. Hệ thống lưu tại private_data/site.db. Chỉ dùng trên máy riêng.

DEMO có hai vị trí, nghiệm thu từng phần, hai lần thanh toán, hai phiên bản bản vẽ mỗi vị trí và khoản giữ lại. Số dư dự thảo là 650.000 VND. Các cờ xác nhận mô phỏng dữ liệu lịch sử giả lập. Không sử dụng như bằng chứng. Bản đóng gói có samples/DEMO.xlsx và samples/DEMO.json. Từ mã nguồn có thể tạo chúng bằng `python -m src.demo samples`.

## Chạy bản thử giai đoạn 1

Dùng Docker Compose v2 trong thư mục gốc. Chạy `docker compose up --build -d`, mở http://127.0.0.1:8765 rồi dừng bằng `docker compose down`. Volume site-data giữ lịch sử. Chỉ chạy cục bộ với dữ liệu giả lập. Không đưa cổng này lên Internet.

Nếu dùng Python 3.12 trên Ubuntu, cài fonts-dejavu-core, tạo môi trường ảo rồi chạy các lệnh sau. Dừng Docker trước để giải phóng cổng 8765.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-phase1.txt
python -m pip install xlwt==1.3.0
python -m unittest discover -s tests -v
python -m pip install playwright
python -m playwright install --with-deps chromium
python tests/browser.py
python -m src.server
```

Bộ kiểm thử đầy đủ cần Docker CLI với Compose v2 để kiểm tra cấu hình. Trên hệ điều hành khác, đặt DOSSIER_FONT tới tệp DejaVuSans.ttf. OS_DB mặc định là site.db. Mặc định một người dùng cục bộ có quyền nhập liệu. Có thể cấp OS_USERS qua môi trường của tiến trình Python dưới dạng đối tượng JSON ánh xạ tên tài khoản tới mảng gồm vai trò editor hoặc viewer và mật khẩu riêng. Không đưa bí mật vào Git. Compose chuyển tiếp OS_USERS từ máy chủ. Phần tử thứ ba tùy chọn của mảng là danh sách ID dự án dạng số. Khi có danh sách, tài khoản chỉ truy cập các dự án được liệt kê và không thể tạo dự án. Khi bỏ phần tử này, quyền áp dụng cho mọi dự án. Basic Auth chỉ phù hợp với bản thử cục bộ.

## Thử một vòng nghiệp vụ

1. Tải mẫu ở [demo.xlsx](http://127.0.0.1:8765/demo.xlsx). Dùng trang tính đang chọn với hàng đầu gồm Mã, Tên công việc, ĐVT, Khối lượng, Đơn giá. Nhập số trực tiếp. Không dùng công thức.
2. Đặt tên dự án thử, nhập văn bản giả lập “Thanh toán theo đợt. Nghiệm thu theo khu vực.”, chọn Excel, ngày bắt đầu và thời lượng. Xem trích dẫn trong Dự toán. Gợi ý dựa vào từ khóa. Trong Tiến độ, chỉnh thứ tự, thời lượng và kiểm tra Gantt cùng mẫu nhật ký trống.
3. Trong Ghi nhận, chọn BT01 và cùng một vị trí cho một chuỗi thử. Nhập ngày, mã dòng chứng từ riêng, khối lượng và chi tiết thực tế của bộ dữ liệu thử. Dùng dấu chấm thập phân. Ghi vật liệu, thí nghiệm, phiếu yêu cầu và phiên bản hoàn công nếu có tài liệu tương ứng. Kiểm tra Chất lượng.
4. Để thử đối chiếu, dùng bộ số liệu giả lập trong tests/test_server.py. Thực hiện 5, nghiệm thu 3, xác nhận đủ điều kiện 2.5, phân bổ 1 và 1.5 trong hai đợt. Chỉ đánh dấu đã kiểm tra khi có xác nhận nguồn tương ứng. Thanh toán vượt 2.5 phải bị từ chối. Trong Quyết toán, nhập khoản điều chỉnh có chứng từ, dùng dấu âm khi giảm. Không có tỷ lệ thuế hoặc giữ lại mặc định.
5. Tải ZIP và mở bộ dự thảo, sổ công trình, project.json và các tệp nguồn trong sources. Dùng GET /api/{id}/history để đối chiếu các phiên bản. Không dùng bản thử để ký hoặc chi tiền.

Xem [trạng thái](docs/PROGRESS.md) và [kiến trúc](docs/ARCHITECTURE.md).
Trong Chất lượng, sửa hai tiêu đề biểu mẫu, lưu và chọn Xem trước PDF. Mỗi phiếu yêu cầu tạo thêm một biên bản dự thảo theo vị trí. Ngày nghiệm thu, kết luận và khối lượng được nghiệm thu vẫn để trống để người có thẩm quyền kiểm tra.

## Nhập Excel và lưu chứng từ

Mở tùy chọn ánh xạ dưới ô Excel, chọn một trang tính bằng tên và dòng tiêu đề. Để nhận diện tự động, bỏ trống cả năm cột. Để ánh xạ thủ công, nhập năm số thứ tự cột khác nhau, bắt đầu từ 1 cho cột A. Sau khi nhập, kiểm tra trang và dòng nguồn trong Dự toán. Giới hạn mỗi lần nhập là 500 mã. Các phiên bản trước khi có chức năng lưu tệp chỉ giữ mã băm của bảng tính.

Trong Ghi nhận, chọn một tệp PDF, PNG hoặc JPEG tối đa 3 MiB nếu có. Dùng cùng mã bản vẽ và thay phiên bản để lưu lần phát hành tiếp theo. Tệp được lưu nguyên byte và kiểm tra SHA-256 khi đọc. Đây là kiểm tra toàn vẹn, chưa xác minh chữ ký hoặc nội dung. ZIP có cả tệp nguồn nên chỉ dùng dữ liệu giả lập. Mỗi khoản điều chỉnh giá trị cần một tham chiếu riêng, đợt, số tiền có dấu và xác nhận đối chiếu bên ngoài. Khoản này không mở rộng khối lượng được phép thanh toán.

## AI cục bộ tùy chọn

Khi chạy bằng Python, cài Ollama chính thức, bật dịch vụ trên 127.0.0.1 cổng 11434 với OLLAMA_NO_CLOUD=1 rồi chạy `ollama pull qwen2.5:1.5b`. Mở Dự toán, chọn Phân tích bằng AI. Kiểm tra dòng trích dẫn, phân loại và trình tự trước khi điền vào biểu mẫu Tiến độ. Chỉ nút cập nhật kế hoạch mới lưu lịch. Dữ liệu gửi cho mô hình gồm văn bản hợp đồng, mã và mô tả BOQ. Nếu dịch vụ không chạy hoặc kết quả không hợp lệ, dự án không thay đổi. Mô hình nhỏ có thể đưa ra lý do sai hoặc bỏ sót điều khoản. Hồ sơ dài có thể vượt cửa sổ ngữ cảnh hoặc thời gian chờ 120 giây.

Với Docker, có thể thêm dịch vụ Ollama dùng chung mạng cục bộ với web.

```sh
docker compose -f compose.yaml -f compose.ai.yaml up --build -d
docker compose -f compose.yaml -f compose.ai.yaml exec ollama ollama pull qwen2.5:1.5b
```

Để thử toàn luồng bằng mô hình thật, chạy Ollama trực tiếp trên máy, để trống cổng 8765 rồi chạy `OS_TEST_AI=1 python tests/browser.py` trong môi trường Python ở trên. CI chạy kiểm thử hợp đồng API mô phỏng phản hồi mô hình và kiểm thử Chromium không cần tải mô hình.

## Đối chiếu từng dòng chứng từ

Khi nhập nghiệm thu, xác nhận đủ điều kiện hoặc thanh toán, chọn mã và nhập vị trí trước. Danh sách đối chiếu hiển thị những dòng trước đó cùng mã và vị trí, lần lượt là phiếu yêu cầu, nghiệm thu hoặc xác nhận đủ điều kiện. Chọn đúng dòng để giới hạn tổng các lần phân bổ theo khối lượng nguồn. Nếu để trống, ứng dụng chỉ kiểm tra lũy kế theo mã và vị trí. Phiếu không có khối lượng chỉ cung cấp tham chiếu. Mã chứng từ của lần ghi nhận mới vẫn bắt buộc.

### Nhập Excel 97–2003
API POST /api nhận cùng trường file base64 cho XLS (BIFF8) và XLSX. Ứng dụng nhận dạng theo nội dung, đọc trang đầu của XLS hoặc trang đang chọn của XLSX nếu không chỉ định tên. Đặt mã có số 0 ở đầu và số cần độ chính xác cao ở định dạng văn bản trước khi nhập. XLS dùng số dấu phẩy động và không thể phục hồi chữ số đã mất trong Excel. Chỉ dùng tệp DEMO không macro. Thư viện xlwt chỉ phục vụ tạo dữ liệu kiểm thử. Dùng node tests/format_vnd.cjs để kiểm tra định dạng tiền.

### Nhập hợp đồng Word
Trong dự án mới, chọn samples/DEMO.xlsx và samples/DEMO.docx từ gói Alpha. Nhập tên dự án, ngày và thời lượng. Đối chiếu nội dung hiển thị trước khi lưu. Các đoạn trong bảng được đọc theo thứ tự XML. Cần kiểm tra riêng số thứ tự tự động, đầu trang, chân trang, ảnh, chú thích và liên kết giữa các ô. Tệp có dấu sửa đổi hoặc khung chữ cần rà soát thủ công. Nếu chọn **Bỏ tệp, giữ văn bản**, chỉ văn bản được lưu. Với bản quét, nhập tay phần đã kiểm tra.

POST /api/contract/preview nhận JSON với trường content là DOCX mã hóa base64, trả về text để rà soát và chưa ghi dự án. POST /api nhận thêm contract_docx cùng chuỗi base64 nếu lưu bản gốc. Trường contract phải khớp văn bản trích. Tổng yêu cầu JSON tối đa 6.000.000 byte. Tải lại bản gốc ở Dự toán hoặc trong sources của ZIP theo SHA-256. Số dòng trích dẫn tính theo văn bản hiển thị. Hệ thống không xác thực chữ ký.

### Kiểm thử 100 công việc và in A4

Trong bản ngoại tuyến dùng samples/DEMO-100. Từ mã nguồn, chạy `python -m src.demo100 Mau100` để tạo BOQ-100.xlsx và Hop-dong.docx. Chọn dự án mới, nhập hai tệp, ngày 04/01/2027, mỗi việc 1 ngày. Thời lượng này chỉ dùng thử. Không ghi nhận thực tế từ tiến độ.

Chọn **Tải hồ sơ ZIP**. Dùng ba trang đầu của du-thao.xlsx để lọc mã. Thư mục in-a4 có danh mục và tiến độ khổ ngang, nhật ký khổ dọc. Biểu đồ có trục thời gian riêng theo nhóm 20 công việc. du-thao.pdf có dấu trang theo mã hồ sơ. Tệp Word cho phép biên tập. Kiểm tra căn cứ, ngày, phạm vi, khối lượng và người có thẩm quyền trước khi hoàn thiện hồ sơ.

Chạy `python -m tests.pilot100 KiemTra100` sau khi cài Playwright và Chromium. Dùng thư mục đích mới. Kịch bản kiểm chứng tạo thêm Tra-cuu-100.pdf cho bộ mẫu này. Trong danh mục nhấp mã BOQ để xem tiến độ, tên việc để xem nhật ký, mã phiếu hoặc biên bản để mở biểu mẫu. Bấm đầu trang biểu mẫu để quay lại danh mục.
