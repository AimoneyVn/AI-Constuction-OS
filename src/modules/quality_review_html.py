"""Local synthetic-only Phase 1 quality review UI."""
from html import escape
from src.modules.quality_review_vi import quality_review_rows_vi


def render_quality_review(documents):
    """Render diagnostics without mutating or approving any record."""
    rows = quality_review_rows_vi(documents)
    fields = ("document_id", "contract_ref", "boq_code", "code", "message")
    body = "".join("<tr>" + "".join(
        "<td>" + escape(str(row[field])) + "</td>" for field in fields
    ) + "</tr>" for row in rows)
    return (
        '<!doctype html><html lang="vi"><meta charset="utf-8">'
        '<title>Kiểm tra hồ sơ chất lượng</title>'
        '<h1>Kiểm tra hồ sơ chất lượng</h1>'
        '<p>Dự thảo — không thay thế phê duyệt có thẩm quyền.</p>'
        f'<p>Số cảnh báo: {len(rows)}</p>'
        '<table><thead><tr><th>Hồ sơ</th><th>Hợp đồng</th>'
        '<th>BOQ</th><th>Mã lỗi</th><th>Cảnh báo</th></tr></thead>'
        f'<tbody>{body}</tbody></table></html>'
    )
