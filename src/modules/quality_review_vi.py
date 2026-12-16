"""Vietnamese read-only diagnostic labels for Phase 1."""
from src.modules.quality_review_view import quality_review_rows

_MESSAGES = {
    "inspection_date": "Thiếu ngày nghiệm thu",
    "actual_quantity": "Thiếu khối lượng thực tế",
    "accepted_quantity": "Thiếu khối lượng nghiệm thu",
    "evidence_ref": "Thiếu tham chiếu bằng chứng",
    "reviewer": "Thiếu người xét duyệt",
    "actual_quantity_invalid": "Khối lượng thực tế không hợp lệ",
    "accepted_quantity_invalid": "Khối lượng nghiệm thu không hợp lệ",
    "accepted_exceeds_actual": "Khối lượng nghiệm thu vượt thực tế",
}


def quality_message_vi(code):
    """Keep unknown codes visible rather than silently hiding diagnostics."""
    return _MESSAGES.get(code, "Cảnh báo chưa có bản dịch: " + code)


def quality_review_rows_vi(documents):
    """Preserve machine-readable codes and add Vietnamese display text."""
    return [dict(row, message=quality_message_vi(row["code"]))
            for row in quality_review_rows(documents)]
