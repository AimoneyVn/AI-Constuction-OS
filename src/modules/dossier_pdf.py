"""Vietnamese draft PDFs with embedded TrueType text."""
import os

from io import BytesIO
from threading import Lock
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate
from src.modules.forms import PROJECT_FIELDS, project_fields

_FONT = "DossierVN"
# ReportLab shares registered TTFont subset state across documents.
_render_lock = Lock()
_FIELDS = (
    ("Mã hồ sơ", "document_id"), ("Hợp đồng", "contract_ref"),
    ("Vị trí", "zone"), ("Phiếu yêu cầu", "request_ref"),
    ("Kỳ yêu cầu", "request_period"), ("Khối lượng yêu cầu", "requested_quantity"),
    ("Mã BOQ", "boq_code"), ("Công việc", "work"),
    ("Đơn vị", "unit"), ("Khối lượng kế hoạch", "planned_quantity"),
    ("Bắt đầu dự kiến", "planned_start"), ("Kết thúc dự kiến", "planned_end"),
    ("Ngày nghiệm thu", "inspection_date"), ("Khối lượng thực hiện", "actual_quantity"),
    ("Khối lượng nghiệm thu", "accepted_quantity"), ("Căn cứ", "evidence_ref"),
    ("Người kiểm tra", "reviewer"),
)


def _header(canvas, doc):
    canvas.setFont(_FONT, 10)
    canvas.setFillColorRGB(.65, .18, .08)
    canvas.drawString(54, A4[1] - 45, "DỰ THẢO — CHƯA PHÊ DUYỆT")
    canvas.drawRightString(A4[0] - 54, A4[1] - 45, f"Trang {doc.page}")


def register_font():
    if _FONT not in pdfmetrics.getRegisteredFontNames():
        font = os.getenv("DOSSIER_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        pdfmetrics.registerFont(TTFont(_FONT, font))


def export_pdf(dossier, path):
    metadata = project_fields(dossier)
    documents = dossier["documents"]
    if not documents or any(item.get("status") != "draft" for item in documents):
        raise ValueError("Expected draft documents")
    buffer = BytesIO()
    with _render_lock:
        register_font()
        heading = ParagraphStyle("title", fontName=_FONT, fontSize=18, leading=24,
                                 textColor="#124854", spaceAfter=20)
        body = ParagraphStyle("field", fontName=_FONT, fontSize=11, leading=16, spaceAfter=6)
        story: list = []
        for item in documents:
            if story:
                story.append(PageBreak())
            story.append(Paragraph(escape(item["title"]), heading))
            item = metadata | item
            fields = PROJECT_FIELDS if "project_name" in item else ()
            for label, key in fields + _FIELDS:
                value = item.get(key)
                text = "Cần bổ sung" if value is None or value == "" else escape(str(value))
                story.append(Paragraph(f"{label}: {text}", body))
            story.append(Paragraph("Kết quả nghiệm thu: Chưa xác nhận", body))
        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=48, rightMargin=48)
        doc.build(story, onFirstPage=_header, onLaterPages=_header)
    with open(path, "xb") as output:
        output.write(buffer.getbuffer())
