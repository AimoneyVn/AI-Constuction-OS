"""Printable daily draft. Only execution rows with matching code and date are facts."""
from io import BytesIO
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate

from .dossier_docx import _layout
from .dossier_pdf import _FONT, _header, _render_lock, register_font
from .forms import PROJECT_FIELDS, project_fields


def _lines(project, index):
    entry = project["diary"][index]
    code, day = entry["boq_code"], str(entry["planned_date"])
    units = {row["code"]: row["unit"] for row in project.get("rows", [])}
    metadata = project_fields(project)
    yield "Form title", f"Nhật ký thi công    /    NK-{index+1:04d}"
    phase = "NGOÀI KẾ HOẠCH" if entry.get("unplanned") else "KẾ HOẠCH"
    yield "Field group", f"{phase}    •    {day}    /    {code}"
    for label, key in PROJECT_FIELDS:
        if metadata.get(key):
            yield "Form field", f"{label}: {metadata[key]}"
    caption = "Công việc BOQ" if entry.get("unplanned") else "Công việc dự kiến"
    yield "Form field", f"{caption}: {entry['planned_work']}"
    events = [(i, e) for i, e in enumerate(project.get("events", []), 1)
              if e["kind"] == "execution" and e["code"] == code and str(e.get("period")) == day]
    if not events:
        yield "Field group", "GHI NHẬN THỰC TẾ    /    Chưa có dòng khớp mã và ngày"
        yield "Form field", "Ngày thực tế: ____________________"
    for row, event in events or [(0, {})]:
        if row:
            yield "Field group", f"THỰC HIỆN    •    {day}    /    Dòng nguồn {row}"
        amount = event.get("quantity")
        for label, value in (("Vị trí", event.get("zone")), ("Chứng từ", event.get("ref")),
                             ("Thời tiết", event.get("weather")), ("Nhân lực", event.get("personnel")),
                             ("Thiết bị", event.get("equipment")),
                             ("Khối lượng thực hiện", f"{amount} {units.get(code, '')}" if amount else ""),
                             ("Ghi chú", event.get("notes"))):
            yield "Form field", f"{label}: {value or '_________________________________________'}"
        if event.get("attachment"):
            yield "Form field", "Tệp nguồn (SHA-256): " + event["attachment"]["sha256"]
    yield "Field group", "Ý KIẾN VÀ CHỈ DẪN"
    for _ in range(2):
        yield "Form field", "_" * 78
    yield "Draft notice", "Người ghi nhật ký                                        Người kiểm tra"


def diary_bytes(project, index, ext):
    if type(index) is not int or not 0 <= index < len(project["diary"]):
        raise ValueError("Không tìm thấy ngày nhật ký")
    output = BytesIO()
    if ext == "docx":
        doc = Document()
        _layout(doc)
        for style, words in _lines(project, index):
            p = doc.add_paragraph(words, style)
            p.paragraph_format.space_after = Pt(7)
        doc.save(output)
    elif ext == "pdf":
        with _render_lock:
            register_font()
            styles = {}
            for name, size, color in (("Form title", 18, "#123449"), ("Field group", 11, "#00786B"),
                                      ("Form field", 10, "#123449"), ("Draft notice", 11, "#123449")):
                styles[name] = ParagraphStyle(name, fontName=_FONT, fontSize=size, leading=size+5,
                                              textColor=color, spaceAfter=8, keepWithNext=name=="Field group",
                                              spaceBefore=7 if name=="Field group" else 0)
            story = [Paragraph(escape(words).replace("\n", "<br/>"), styles[style])
                     for style, words in _lines(project, index)]
            doc_pdf = SimpleDocTemplate(output, pagesize=A4, leftMargin=48, rightMargin=48,
                                        topMargin=58, bottomMargin=55, title="Nhật ký thi công")
            doc_pdf.build(story, onFirstPage=_header, onLaterPages=_header)
    else:
        raise ValueError("Cần PDF hoặc DOCX")
    return output.getvalue()
