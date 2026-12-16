"""Local synthetic-only Phase 1 quality review UI."""
from html import escape
from src.modules.quality_review_vi import quality_review_rows_vi


def render_quality_review(documents, *, planned=False):
    """Render diagnostics without mutating or approving any record."""
    note = "Chỉ kiểm tra trường trên mẫu kế hoạch. Đối chiếu riêng với hồ sơ thực tế tại từng vị trí." if planned else ""
    rows = quality_review_rows_vi(documents)
    fields = ("document_id", "contract_ref", "boq_code", "code", "message")
    body = "".join("<tr>" + "".join(
        "<td>" + escape(str(row[field])) + "</td>" for field in fields
    ) + "</tr>" for row in rows)
    return (
        '<!doctype html><html lang="vi"><meta charset="utf-8">'
        '<title>Kiểm tra hồ sơ chất lượng</title>'
        '<style>body{font:16px/1.55 system-ui;margin:4%;color:#18374b}table{border-collapse:collapse;width:100%}'
        'td,th{padding:8px;text-align:left;border:1px solid #dce2e6;overflow-wrap:anywhere}'
        'th{background:#006c60;color:white;position:sticky;top:0}td:nth-child(2){max-width:12em;font-size:12px}'
        'tr:nth-child(even){background:#f3f7f8}</style>'
        '<h1>Kiểm tra hồ sơ chất lượng</h1>'
        f"<p>{note}</p>"
        '<p>Dự thảo — không thay thế phê duyệt có thẩm quyền.</p>'
        f'<p>Số cảnh báo: {len(rows)}</p>'
        '<table><thead><tr><th>Hồ sơ</th><th>Hợp đồng</th>'
        '<th>BOQ</th><th>Mã lỗi</th><th>Cảnh báo</th></tr></thead>'
        f'<tbody>{body}</tbody></table></html>'
    )
