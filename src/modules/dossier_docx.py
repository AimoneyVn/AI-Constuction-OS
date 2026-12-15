"""Word export for draft inspection documents."""
from pathlib import Path
from tempfile import NamedTemporaryFile
import os


def export_docx(dossier, path):
    from docx import Document
    documents = dossier["documents"]
    if not documents:
        raise ValueError("Cannot export an empty draft dossier")
    doc = Document()
    for index, item in enumerate(documents):
        if item["status"] != "draft":
            raise ValueError("Only draft documents supported")
        if index:
            doc.add_page_break()
        doc.add_heading(item["title"], 0)
        doc.add_paragraph("DỰ THẢO — CHƯA PHÊ DUYỆT")
        for label, key in (
            ("Mã hồ sơ", "document_id"), ("Hợp đồng", "contract_ref"),
            ("Vị trí", "zone"), ("Phiếu yêu cầu", "request_ref"),
            ("Kỳ yêu cầu", "request_period"), ("Khối lượng yêu cầu", "requested_quantity"),
            ("Mã BOQ", "boq_code"), ("Công việc", "work"),
            ("Đơn vị", "unit"), ("Khối lượng kế hoạch", "planned_quantity"),
            ("Ngày nghiệm thu", "inspection_date"), ("Khối lượng thực hiện", "actual_quantity"),
            ("Khối lượng nghiệm thu", "accepted_quantity"), ("Căn cứ", "evidence_ref")):
            value = item.get(key)
            doc.add_paragraph(f"{label}: {value if value is not None else 'Cần bổ sung'}")
        doc.add_paragraph("Kết quả nghiệm thu: Chưa xác nhận")
        doc.add_paragraph("Đại diện các bên: __________________")
    destination = Path(path)
    staged_path = None
    try:
        with NamedTemporaryFile(dir=destination.parent, suffix=".docx.tmp",
                                delete=False) as staged:
            staged_path = Path(staged.name)
            doc.save(staged)
            staged.flush()
            os.fsync(staged.fileno())
        os.link(staged_path, destination)
    finally:
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)
