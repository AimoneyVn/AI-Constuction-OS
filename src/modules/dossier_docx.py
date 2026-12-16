"""Word export for draft inspection documents."""
from pathlib import Path
from tempfile import NamedTemporaryFile
import os

from src.modules.forms import PROJECT_FIELDS, project_fields


def _layout(doc):
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    page = doc.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    page.left_margin, page.right_margin = Mm(22), Mm(16)
    page.top_margin, page.bottom_margin = Mm(19), Mm(20)
    page.header_distance = page.footer_distance = Mm(10)
    navy, teal = "123449", "00786B"

    def style(name, size, color, bold=False, after=3):
        s = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.font.name = "Arial"
        s.font.size = Pt(size)
        s.font.bold = bold
        s.font.color.rgb = RGBColor.from_string(color)
        fmt = s.paragraph_format
        fmt.space_before, fmt.space_after = Pt(0), Pt(after)
        fmt.line_spacing = 1.08
        return s

    title = style("Form title", 17, navy, True)
    title.paragraph_format.keep_with_next = True
    style("Draft notice", 9, "973D21", True)
    group = style("Field group", 10, teal, True, 5)
    group.paragraph_format.space_before = Pt(8)
    group.paragraph_format.keep_with_next = True
    field = style("Form field", 10, navy)
    field.paragraph_format.tab_stops.add_tab_stop(Mm(51))
    field.paragraph_format.tab_stops.add_tab_stop(Mm(171), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    style("Record margin", 9, teal, True)
    for part in (page.header, page.footer):
        line = part.paragraphs[0]
        line.style = "Record margin"
        line.paragraph_format.tab_stops.add_tab_stop(Mm(171), WD_TAB_ALIGNMENT.RIGHT)
    page.header.paragraphs[0].add_run("CONSTRUCTION OS    /    VN\tHỒ SƠ CHẤT LƯỢNG")
    footer = page.footer.paragraphs[0]
    footer.add_run("DỰ THẢO — CHƯA PHÊ DUYỆT\tTrang ")
    for key in ("PAGE", "NUMPAGES"):
        if key == "NUMPAGES":
            footer.add_run(" / ")
        number = OxmlElement("w:fldSimple")
        number.set(qn("w:instr"), key)
        footer._p.append(number)


def export_docx(dossier, path):
    from docx import Document
    from docx.shared import Pt, RGBColor

    metadata = project_fields(dossier)
    documents = dossier["documents"]
    if not documents:
        raise ValueError("Cannot export an empty draft dossier")
    doc = Document()
    _layout(doc)
    for index, item in enumerate(documents):
        if item["status"] != "draft":
            raise ValueError("Only draft documents supported")
        title = doc.add_paragraph(item["title"], "Form title")
        title.paragraph_format.page_break_before = index > 0
        doc.add_paragraph("DỰ THẢO — CHƯA PHÊ DUYỆT", "Draft notice")
        item = metadata | item
        fields = PROJECT_FIELDS if "project_name" in item else ()
        groups = (
            ("01    /    THÔNG TIN HỒ SƠ", (("Mã hồ sơ", "document_id"),) + fields +
             (("Hợp đồng", "contract_ref"),)),
            ("02    /    CÔNG VIỆC THEO KẾ HOẠCH", (
                ("Mã BOQ", "boq_code"), ("Công việc", "work"), ("Đơn vị", "unit"),
                ("Khối lượng kế hoạch", "planned_quantity"), ("Bắt đầu dự kiến", "planned_start"),
                ("Kết thúc dự kiến", "planned_end"))),
            ("03    /    PHẠM VI YÊU CẦU", (
                ("Vị trí", "zone"), ("Phiếu yêu cầu", "request_ref"),
                ("Kỳ yêu cầu", "request_period"), ("Khối lượng yêu cầu", "requested_quantity"))),
            ("04    /    KIỂM TRA TẠI HIỆN TRƯỜNG", (
                ("Ngày nghiệm thu", "inspection_date"), ("Khối lượng thực hiện", "actual_quantity"),
                ("Khối lượng nghiệm thu", "accepted_quantity"), ("Căn cứ", "evidence_ref"),
                ("Người kiểm tra", "reviewer"))),
        )
        for heading, pairs in groups:
            doc.add_paragraph(heading, "Field group")
            for label, key in pairs:
                line = doc.add_paragraph(style="Form field")
                line.add_run(label + ":\t").bold = True
                value = item.get(key)
                if value in (None, ""):
                    line.add_run("Cần bổ sung  \t").font.color.rgb = RGBColor.from_string("657582")
                    line.paragraph_format.space_after = Pt(7)
                else:
                    run = line.add_run(str(value))
                    if key == "contract_ref":
                        run.font.size = Pt(8)
        doc.add_paragraph("Kết quả nghiệm thu: Chưa xác nhận", "Draft notice")
        doc.add_paragraph("Ghi chú:\t\t", "Form field")
        doc.add_paragraph("Đại diện các bên: __________________", "Form field")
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
