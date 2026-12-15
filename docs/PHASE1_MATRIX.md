# Ma trận kiểm chứng Alpha

Nguồn đối chiếu là MASTER_SPEC.md v0.1, ROADMAP.md (thứ tự sửa ngày 14/12/2026), DATA_V02.md và QUANTITY_REDUCTIONS.md. Mỗi dòng có trọng số bằng nhau. Tỷ lệ là số dòng DONE chia tổng số dòng, không phải tỷ lệ nỗ lực. Bằng chứng kiểm thử dùng đường dẫn tương đối dưới tests/. Các mô tả scaffold trong MODULES.md và giới hạn cũ của PHASE1_BOQ.md, PHASE1_DOSSIER.md mô tả thời điểm trước khi tích hợp web. Giai đoạn 2 không thuộc mẫu số.

| ID | Yêu cầu và tiêu chí nghiệm thu | Module và file | Trạng thái | Bằng chứng | Còn thiếu |
|---|---|---|---|---|---|
| P0.1 | Sổ V0.2 bất biến, chặn liên kết chéo | database/schema_v02.sql | DONE | test_data_v02.py, test_v02_integrity.py | — |
| P0.2 | Giảm trần không xóa số thực hiện | src/modules/final_account.py | DONE | test_quantity_reductions.py, test_alpha.py | — |
| P0.3 | Sao chép sổ V0.2 sang lược đồ mới, đối chiếu trước khi công bố | src/migrate_v02.py | DONE | test_migrate_v02.py, thử với schema từ 5d13732 | — |
| P1.1 | Nhập XLS BIFF8 và XLSX, chọn trang, cột, truy vết dòng | src/modules/boq_import.py | DONE | test_mapping.py, test_boq_xls.py, browser.py | — |
| P1.2 | Chặn trùng, sai đơn vị, bảo toàn số Excel | src/modules/boq_import.py | DONE | test_boq_integrity.py, test_inputs.py | — |
| P1.3 | Nhập lại an toàn, giao dịch nguyên tử | src/store.py | DONE | test_migrations.py, test_alpha.py | — |
| P2.1 | Nâng cấp SQLite giữ lịch sử và file | src/store.py | DONE | test_migrations.py, test_backup.py | — |
| P2.2 | Dự án, hợp đồng, nhà thầu, công trình, gói việc | src/server.py | DONE | test_alpha.py, test_contract_upload.py, browser.py | — |
| P2.3 | Phân quyền đọc ghi, giới hạn dự án | src/server.py | DONE | test_server.py | — |
| P2.4 | Nhật vết, cấu hình, lỗi API và tra cứu | src/server.py | DONE | test_alpha.py, browser.py, test_server.py | — |
| P3.1 | Trích dẫn hợp đồng, đề xuất mã và thứ tự tách khỏi xác nhận | src/modules/ai_review.py | DONE | test_ai_review.py, browser.py tại 5d13732 | — |
| P3.2 | Gantt chỉnh được, lập mẫu nhật ký không sinh thực tế | src/modules/dossier_schedule.py | DONE | test_dossier_schedule.py, test_server.py | — |
| P3.3 | Nhật ký, vật liệu, thí nghiệm theo mã và vị trí | src/modules/quality.py | DONE | test_quality.py, test_server.py | — |
| P3.4 | Phiếu và nghiệm thu từng phần nhiều khu vực | src/modules/forms.py, trace.py | DONE | test_trace.py, test_server.py | — |
| P3.5 | Việc che khuất có bằng chứng và xác nhận nguồn | src/modules/hidden_work.py | DONE | test_alpha.py | — |
| P3.6 | Hoàn công, tệp nguồn, phiên bản | src/modules/evidence.py, quality.py | DONE | test_quality.py, test_server.py | — |
| P3.7 | Phát sinh xác nhận, nhiều kỳ, chặn thanh toán trùng | src/modules/final_account.py | DONE | test_finance.py, test_server.py | — |
| P3.8 | Quyết toán thập phân có căn cứ | src/modules/settlement.py | DONE | test_settlement.py | — |
| P4.1 | Cấu hình hồ sơ thiếu theo phạm vi | src/modules/documents.py | DONE | test_documents.py, test_alpha.py, browser.py | — |
| P4.2 | Biểu mẫu dự thảo, tiêu đề và dữ liệu dự án | src/modules/forms.py | DONE | test_template_fields.py, test_server.py | — |
| P4.3 | Đọc lại DOCX XLSX PDF, giữ nguyên lịch sử | src/modules/dossier_*.py | DONE | test_dossier_docx.py, test_dossier_xlsx.py, test_pdf.py | — |
| P5.1 | Giao diện tiếng Việt, xử lý lỗi, quyền và trạng thái | frontend/app.html | DONE | browser.py, test_alpha.py | — |
| P6.1 | Kiểm thử trình duyệt, khởi động lại và đối chiếu | tests/browser.py | DONE | browser.py (đọc lại ZIP và đối chiếu sau restart) | — |
| P7.1 | DEMO đủ thử quy trình | samples, src/server.py | DONE | test_demo.py, browser.py | — |
| P8.1 | Windows cài, chạy, dừng | setup.bat, start.bat, stop.bat | DONE | test_packaging.py, windows-smoke.ps1 trên Windows CI 49467844163 (native) | — |
| P8.2 | Sao lưu và phục hồi không ghi đè | src/backup.py | DONE | test_backup.py, test_alpha.py | — |
| P9.1 | Kiểm tra quyền, tệp, đầu vào, bí mật | src/server.py, src/modules/evidence.py | DONE | test_alpha.py, test_server.py, test_boq_integrity.py, kiểm tra mẫu bí mật trong Git | — |
| P9.2 | Build, CI, gói ứng viên, hướng dẫn | Dockerfile, .github/workflows/tests.yml | DONE | CI 49467844163, scripts/package_alpha.py, WINDOWS.md | — |
| GATE | Xác nhận của người có thẩm quyền | docs/ROADMAP.md | BLOCKED | Chưa có biên bản | Chờ nghiệm thu trước Giai đoạn 2 |

Phạm vi bằng chứng

- P2.2 quản lý một bộ thông tin công trình, hạng mục, nhà thầu và gói việc trên mỗi dự án. Nhiều vị trí và đợt được ghi trong sự kiện. Hợp đồng và BOQ gốc bất biến.
- P3.5 người nhập đánh dấu công việc che khuất. Hệ thống kiểm tra tệp và tham chiếu xác nhận, không xác thực chữ ký.
- P8.1 kiểm thử vòng đời BAT ở chế độ Python trực tiếp. Docker đã chạy trên Linux, chưa xác minh Docker Desktop trên Windows.
- P9.1 là kiểm thử hồi quy nội bộ và rà soát mẫu bí mật thông dụng. Không thay thế kiểm toán độc lập. P9.2 chỉ đóng gói ứng viên.

Theo 29 dòng trên, 28 DONE và 1 BLOCKED, tương đương 96,55%. GATE chưa đạt. Đây là tỷ lệ theo tiêu chí, không phải quyết định phát hành.
