"""Vietnamese draft PDFs with embedded TrueType text."""
import os

from io import BytesIO
from threading import Lock
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle, Spacer
from reportlab.lib import colors
from src.modules.forms import PROJECT_FIELDS, project_fields

_FONT = "DossierVN"
# ReportLab shares registered TTFont subset state across documents.
_render_lock = Lock()


def _header(canvas, doc):
    canvas.setFont(_FONT, 10)
    canvas.setFillColorRGB(.65, .18, .08)
    canvas.drawString(54, A4[1] - 45, "DỰ THẢO — CHƯA PHÊ DUYỆT")
    canvas.drawRightString(A4[0] - 54, A4[1] - 45, f"Trang {doc.page}")


def register_font():
    if _FONT not in pdfmetrics.getRegisteredFontNames():
        font = os.getenv("DOSSIER_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        pdfmetrics.registerFont(TTFont(_FONT, font))


class _IndexedForms(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        bookmark = getattr(flowable, "form_bookmark", None)
        if bookmark:
            key, label = bookmark
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(label, key, level=0)


def export_pdf(dossier, path):
    metadata = project_fields(dossier)
    documents = dossier["documents"]
    if not documents or any(item.get("status") != "draft" for item in documents):
        raise ValueError("Expected draft documents")
    buffer = BytesIO()
    with _render_lock:
        register_font()
        title = ParagraphStyle("title", fontName=_FONT, fontSize=19, leading=24,
                               textColor="#123449", spaceAfter=8)
        band = ParagraphStyle("band", fontName=_FONT, fontSize=10, leading=13,
                              textColor="white", backColor="#00786B", borderPadding=5,
                              leftIndent=5, rightIndent=5, spaceBefore=14, spaceAfter=5,
                              keepWithNext=True)
        body = ParagraphStyle("field", fontName=_FONT, fontSize=10, leading=14, textColor="#123449")
        story: list = []
        width = A4[0] - 108
        rule = colors.HexColor("#B9CDCE")

        def block(label, fields):
            story.append(Paragraph(label, band))
            rows: list[list] = []
            spans = []
            for group in fields:
                row = []
                for caption, key in group:
                    value = item.get(key)
                    text = ('<font color="#586E79">Cần bổ sung</font>'
                            if value is None or value == "" else escape(str(value)))
                    row.append(Paragraph(f"{caption}: {text}", body))
                if len(row) == 1:
                    spans.append(("SPAN", (0, len(rows)), (1, len(rows))))
                    row.append("")
                rows.append(row)
            style = TableStyle([
                ("GRID", (0, 0), (-1, -1), .45, rule),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#F1F6F7")]),
                *spans,
            ])
            story.append(Table(rows, colWidths=[width/2] * 2, style=style, splitInRow=1))

        for record in documents:
            item = metadata | record
            if story:
                story.append(PageBreak())
            heading = Paragraph(escape(item["title"]), title)
            heading.form_bookmark = (f"form{len(story)}",
                                     f"{item['boq_code']} • {item['document_id']} • {item['title']}")
            story.append(heading)
            project_rows = []
            if "project_name" in item:
                project_rows = [PROJECT_FIELDS[:1], PROJECT_FIELDS[1:3], PROJECT_FIELDS[3:]]
            block("01    Thông tin hồ sơ", [
                [("Mã hồ sơ", "document_id"), ("Mã BOQ", "boq_code")],
                *project_rows, [("Hợp đồng", "contract_ref")]])
            block("02    Công việc và kế hoạch dự kiến", [
                [("Công việc", "work")],
                [("Đơn vị", "unit"), ("Khối lượng kế hoạch", "planned_quantity")],
                [("Bắt đầu dự kiến", "planned_start"), ("Kết thúc dự kiến", "planned_end")]])
            block("03    Phạm vi yêu cầu", [
                [("Vị trí", "zone"), ("Phiếu yêu cầu", "request_ref")],
                [("Kỳ yêu cầu", "request_period"), ("Khối lượng yêu cầu", "requested_quantity")]])
            block("04    Kiểm tra tại hiện trường", [
                [("Ngày nghiệm thu", "inspection_date"), ("Người kiểm tra", "reviewer")],
                [("Khối lượng thực hiện", "actual_quantity"), ("Khối lượng nghiệm thu", "accepted_quantity")],
                [("Căn cứ", "evidence_ref")]])
            story.append(Spacer(1, 12))
            story.append(Paragraph("Kết quả nghiệm thu: Chưa xác nhận", body))
            note = ("Nội dung đề nghị, thời gian và địa điểm"
                    if item["document_id"].endswith("-1") else "Ý kiến kiểm tra và nội dung cần bổ sung")
            story.append(Table([[Paragraph(note, body)], [""], [""]], colWidths=[width],
                               rowHeights=[24, 24, 24], style=[
                                   ("LINEBELOW", (0, 1), (0, -1), .5, rule),
                                   ("LEFTPADDING", (0, 0), (0, -1), 0)]))
            story.append(Spacer(1, 14))
            story.append(Paragraph("Đại diện các bên (ghi họ tên, chức vụ khi hoàn thiện hồ sơ)", body))
        doc = _IndexedForms(buffer, pagesize=A4, leftMargin=48, rightMargin=48,
                                topMargin=56, bottomMargin=44, title="Hồ sơ nghiệm thu dự thảo")
        doc.build(story, onFirstPage=_header, onLaterPages=_header)
    with open(path, "xb") as output:
        output.write(buffer.getbuffer())
