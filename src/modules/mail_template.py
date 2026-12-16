"""Unbound Word Mail Merge form. The user selects the workbook and record in Word."""
from io import BytesIO

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor


def _merge(p, name):
    def marker(kind):
        char = OxmlElement("w:fldChar")
        char.set(qn("w:fldCharType"), kind)
        p.add_run()._r.append(char)

    marker("begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = f" MERGEFIELD {name} "
    p.add_run()._r.append(instruction)
    marker("separate")
    p.add_run(f"«{name}»")
    marker("end")


def template_bytes() -> bytes:
    doc = Document()
    page = doc.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    page.left_margin, page.right_margin = Mm(22), Mm(18)
    page.top_margin, page.bottom_margin = Mm(20), Mm(20)
    page.header_distance, page.footer_distance = Mm(10), Mm(10)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string("123449")
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.12

    def label(p, words, size=10, color="00786B"):
        run = p.add_run(words)
        run.bold = True
        run.font.size = Pt(size)
        run.font.color.rgb = RGBColor.from_string(color)

    def section(title):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        label(p, title)

    label(page.header.paragraphs[0], "CONSTRUCTION OS VN    /    HỒ SƠ CHẤT LƯỢNG")
    label(page.footer.paragraphs[0], "DỰ THẢO   •   Chưa phê duyệt. Đối chiếu hồ sơ và hiện trường trước khi ký.", 9, "95441C")
    label(doc.add_paragraph(), "Biên bản nghiệm thu công việc", 18, "123449")
    p = doc.add_paragraph()
    for title, key in (("Số   ", "MaBienBan"), ("      Phiếu yêu cầu   ", "MaPhieu")):
        label(p, title)
        _merge(p, key)
    section("01    /    THÔNG TIN CÔNG TRÌNH")
    for title, key in (("Dự án", "DuAn"), ("Công trình", "CongTrinh"), ("Hạng mục", "HangMuc"),
                       ("Gói thầu", "GoiThau"), ("Nhà thầu", "NhaThau")):
        p = doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(Mm(34))
        p.add_run(title + "\t").bold = True
        _merge(p, key)
    section("02    /    CÔNG VIỆC THEO KẾ HOẠCH")
    p = doc.add_paragraph()
    _merge(p, "MaCV")
    p.add_run("    /    ")
    _merge(p, "CongViec")
    p = doc.add_paragraph("Khối lượng dự kiến    ")
    _merge(p, "KhoiLuongKH")
    p.add_run(" ")
    _merge(p, "DonVi")
    p = doc.add_paragraph("Thời gian dự kiến    ")
    _merge(p, "BatDauKH")
    p.add_run("    –    ")
    _merge(p, "KetThucKH")
    section("03    /    GHI NHẬN TẠI HIỆN TRƯỜNG")
    for title in ("Ngày, giờ và vị trí nghiệm thu", "Thành phần tham gia", "Căn cứ và tài liệu kèm theo",
                  "Khối lượng thực hiện và đơn vị", "Khối lượng nghiệm thu và đơn vị",
                  "Đánh giá chất lượng", "Kết luận và yêu cầu xử lý"):
        p = doc.add_paragraph(title)
        p.paragraph_format.space_before = Pt(6)
        border = OxmlElement("w:pBdr")
        line = OxmlElement("w:bottom")
        for key, value in (("val", "single"), ("color", "BCCDCF"), ("sz", "4"), ("space", "3")):
            line.set(qn("w:" + key), value)
        border.append(line)
        p._p.get_or_add_pPr().insert_element_before(border, "w:spacing")
    section("04    /    ĐẠI DIỆN CÁC BÊN")
    doc.add_paragraph("Ghi rõ họ tên, chức vụ và ký sau khi kiểm tra.")
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()
