# V0.2 data prototype
Fresh SQLite schema, not a migration. Integer scaled quantities per BOQ. Scope ledger enforces executed >= accepted >= eligible >= allocated; immutable events. Supports locations, packages, batches, revisions, interfaces, change requests and hidden-work evidence references. Limitations: spatial overlap, contract ceilings, correction events, approval authority, payment periods, migrations and production concurrency remain pending. Evidence references do not establish authenticity. Synthetic data only.
 
## Project boundaries
Insert triggers reject cross-project location parents, batch locations/revisions, BOQ links and interface links. Ownership links and BOQ units/scales cannot be changed in place. This is a fresh-schema change, not an existing database migration. Foreign keys must be enabled on every connection. Direct database administration and historical corrections remain outside this prototype.

## Contract eligibility ceiling
Eligibility totals across all scopes of a BOQ cannot exceed its immutable baseline plus recorded positive approved variations. Execution and acceptance may exceed baseline to preserve factual records. Variations require an existing approved same-project change and nonblank approval reference; one entry per change and BOQ. Referenced changes and variation entries are immutable. Approval status and references are externally supplied, not authenticated by this prototype. Negative variations, reversals, payment periods, spatial overlap and migration remain unsupported. This ceiling is a conservative prototype policy, not a universal contractual rule.

## Ledger hardening
BEFORE INSERT guards reject duplicate event IDs and variation IDs or business keys, including INSERT OR REPLACE with recursive triggers disabled. The reduction extension has an equivalent guard. Existing databases need a migration; this change applies to fresh schema loads. Foreign keys must still be enabled per connection.

## Nâng cấp sổ V0.2 độc lập

Chạy `python -m src.migrate_v02 before.db after.db` khi đã dừng các tiến trình ghi. Đầu vào phải là sổ V0.2 có đúng các bảng chuẩn, có hoặc không có phần giảm khối lượng. Đầu ra phải là đường dẫn mới trong thư mục hỗ trợ hard link. Công cụ đọc nguồn ở chế độ chỉ đọc, nạp lại quan hệ theo phụ thuộc và các bước khối lượng theo loại, kiểm tra từng hàng, khóa ngoại và phát hành tệp mới khi hợp lệ. Không xem thứ tự lưu vật lý là thứ tự thời gian. Tránh dùng với các bản có trigger, index hoặc view riêng vì chỉ dữ liệu trong bảng chuẩn được chuyển. Không dùng để chuyển V0.1 hoặc nhập vào SQLite web.

Kho web tự chuyển đổi bảng snapshot cũ khi mở. Sao chép an toàn kho cũ trước khi nâng cấp, bao gồm nhật ký WAL nếu còn. Công cụ src.backup chỉ chấp nhận phiên bản web hiện tại và kiểm tra cấu trúc, khóa ngoại, nội dung SHA-256 và tệp còn thiếu. Luôn giữ lại bản gốc.

Drawing provenance: once a batch references a revision, its source_ref and version cannot be changed. Register a new revision for subsequent batches. Unreferenced revisions remain editable. This guard applies to the fresh schema; existing databases require migration before relying on it.
