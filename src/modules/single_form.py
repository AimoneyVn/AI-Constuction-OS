"""One printable sheet and a flat, macro-free Word mail merge data source."""
from datetime import date
from io import BytesIO

import xlsxwriter

HEADERS = ("MaCV", "CongViec", "DonVi", "KhoiLuongKH", "BatDauKH", "KetThucKH",
           "MaPhieu", "MaBienBan", "DuAn", "CongTrinh", "HangMuc", "NhaThau", "GoiThau")
TYPES = ("Biên bản", "Phiếu yêu cầu", "Nhật ký")


def data_rows(p):
    plan = {item["boq_code"]: item for item in p["schedule"]}
    forms = {(d["boq_code"], d["document_id"][-1]): d["document_id"]
             for d in p["documents"] if not d.get("request_ref")}
    details = [p.get(key) or "Cần bổ sung" for key in ("name", "building", "section", "contractor", "package")]
    for job in p["register"]:
        code = job["boq_code"]
        dates = [date.fromisoformat(str(plan[code][key])).strftime("%d/%m/%Y")
                 for key in ("planned_start", "planned_end")]
        yield [code, job["work"], job["unit"], str(job["planned_quantity"]), *dates,
               forms[code, "1"], forms[code, "2"], *details]


def workbook_bytes(project):
    rows = list(data_rows(project))
    if not rows or any(len(x.encode("utf-16-le")) > 65534 for row in rows for x in row):
        raise ValueError("Cần dữ liệu phù hợp giới hạn ô Excel")
    out = BytesIO()
    book = xlsxwriter.Workbook(out, {"in_memory": True, "strings_to_urls": False, "strings_to_formulas": False})
    page = book.add_worksheet("In")
    data = book.add_worksheet("DuLieu")
    navy, teal, ink = "#123449", "#00786B", "#193D50"

    def fmt(**props):
        return book.add_format(dict(font_name="Arial", font_size=10, font_color=ink,
                                    valign="vcenter", text_wrap=True, indent=1) | props)

    band = fmt(bg_color=navy, font_color="white", bold=True)
    group = fmt(bg_color=teal, font_color="white", bold=True)
    title = fmt(font_size=16, bold=True, font_color=navy, align="center", indent=0)
    label = fmt(bg_color="#EAF2F4", font_size=9, bold=True, align="left")
    select = fmt(locked=False, bg_color="#FFE8A3", bold=True, font_size=11)
    field = fmt(bottom=1, bottom_color="#CEDDE1")
    alert = fmt(font_color="#9A4319", font_size=9, bold=True)
    center = fmt(align="center", bold=True, indent=0)
    for sheet in (page, data):
        sheet.hide_gridlines(2)
        sheet.set_paper(9)
    data.freeze_panes(1, 1)
    data.set_row(0, 30)
    data.write_row(0, 0, HEADERS, band)
    for col_num, width in enumerate((14, 48, 12, 19, 17, 17, 18, 18, 40, 30, 30, 26, 18)):
        data.set_column(col_num, col_num, width)
    stripe = fmt(bg_color="#EEF6F4", num_format="@")
    plain = fmt(num_format="@")
    for i, row in enumerate(rows, 1):
        data.set_row(i, 35)
        data.write_row(i, 0, row, stripe if i % 2 else plain)
    data.autofilter(0, 0, len(rows), len(HEADERS)-1)
    data.set_landscape()
    data.fit_to_pages(1, 0)
    data.repeat_rows(0)
    book.define_name("MaCongViec", f"=DuLieu!$A$2:$A${len(rows)+1}")
    page.set_portrait()
    page.fit_to_pages(1, 1)
    page.center_horizontally()
    page.set_margins(.55, .45, .45, .48)
    page.set_footer("&LDỰ THẢO   /   CHƯA PHÊ DUYỆT&R&P / &N", {"margin": .24})
    page.print_area("A1:F29")
    page.set_zoom(90)
    for i, width in enumerate([16, 14, 12, 15, 15, 15]):
        page.set_column(i, i, width)
    page.set_column("H:H", 8, None, {"hidden": True})
    page.set_default_row(22)
    page.set_selection("B4")
    page.protect("", {"select_locked_cells": False})
    page.merge_range("A1:F1", "CONSTRUCTION OS     /     HỒ SƠ THI CÔNG", band)
    page.merge_range("A2:F2", "Chọn mã và mẫu tại ô vàng. Nhấn Ctrl + P để in trang hiện tại.", fmt(font_color=teal, align="left"))
    page.set_row(0, 25)
    page.set_row(1, 25)
    page.set_row(2, 5)
    page.write("A4", "Mã công việc", label)
    page.merge_range("B4:C4", rows[0][0], select)
    page.write("D4", "Loại hồ sơ", label)
    page.merge_range("E4:F4", TYPES[0], select)
    page.set_row(3, 29)
    for cell, source in (("B4", "=MaCongViec"), ("E4", list(TYPES))):
        page.data_validation(cell, {"validate": "list", "source": source, "ignore_blank": False,
                                    "error_message": "Hãy chọn một mục trong danh sách."})
    # Literal comparisons also support BOQ codes containing wildcard characters.
    page.write_formula("H1", '=IF(AND(B4<>"",SUMPRODUCT(--(MaCongViec=B4))=1),SUMPRODUCT(--(MaCongViec=B4),ROW(MaCongViec))-1,0)', None, 1)
    page.write_formula("H2", '=IF(E4="Biên bản",1,IF(E4="Phiếu yêu cầu",2,IF(E4="Nhật ký",3,0)))', None, 1)

    def put(area, formula, initial, style=field):
        cell = area.split(":")[0]
        if ":" in area:
            page.merge_range(area, "", style)
        page.write_formula(cell, '=IF(OR($H$1=0,$H$2=0),"",' + formula + ')', style, initial)

    def lookup(col):
        return f'INDEX(DuLieu!${col}$2:${col}${len(rows)+1},$H$1)'

    def choices(area, a, b, c, style=field):
        put(area, f'CHOOSE($H$2,"{a}","{b}","{c}")', a, style)

    page.merge_range("A5:F5", "", title)
    page.set_row(4, 38)
    page.write_formula("A5", '=IF(OR(H1=0,H2=0),"KIỂM TRA MÃ VÀ LOẠI HỒ SƠ",CHOOSE(H2,"BIÊN BẢN NGHIỆM THU CÔNG VIỆC","PHIẾU YÊU CẦU NGHIỆM THU","NHẬT KÝ THI CÔNG"))', title, "BIÊN BẢN NGHIỆM THU CÔNG VIỆC")
    page.write("A6", "Số hồ sơ", label)
    put("B6:C6", f'CHOOSE(H2,{lookup("H")},{lookup("G")},"Chưa cấp số")', rows[0][7])
    page.merge_range("D6:F6", "DỰ THẢO  •  CHƯA PHÊ DUYỆT", alert)
    page.merge_range("A7:F7", "01    THÔNG TIN CÔNG TRÌNH", group)
    for n, (caption, col) in enumerate(zip(("Dự án", "Công trình", "Hạng mục", "Nhà thầu", "Gói việc"), "IJKLM"), 8):
        page.write(f"A{n}", caption, label)
        put(f"B{n}:F{n}", lookup(col), rows[0][ord(col)-65])
    page.merge_range("A13:F13", "02    CÔNG VIỆC THEO KẾ HOẠCH", group)
    page.set_row(13, 38)
    for cell, caption, area, col in [("A14","Nội dung","B14:F14","B"), ("A15","Đơn vị","B15:C15","C"),
                                     ("D15","KL dự kiến","E15:F15","D"), ("A16","Bắt đầu","B16:C16","E"),
                                     ("D16","Kết thúc","E16:F16","F")]:
        page.write(cell, caption, label)
        put(area, lookup(col), rows[0][ord(col)-65])
    choices("A17:F17", "03    NỘI DUNG KIỂM TRA", "03    NỘI DUNG ĐỀ NGHỊ", "03    GHI NHẬN THỰC TẾ", group)
    for n, captions in enumerate([("Vị trí, thời gian", "Vị trí đề nghị", "Ngày, vị trí"),
                                   ("Căn cứ", "Thời gian", "Thời tiết"),
                                   ("KL thực hiện", "KL đề nghị", "Nhân lực"),
                                   ("KL nghiệm thu", "Hồ sơ kèm theo", "Thiết bị"),
                                   ("Kết quả", "Người nhận", "Khối lượng"),
                                   ("Ý kiến các bên", "Ghi chú", "Sự việc, chỉ dẫn")], 18):
        page.set_row(n-1, 31)
        choices(f"A{n}", *captions, style=label)
        page.merge_range(f"B{n}:F{n}", "", field)
    page.merge_range("A24:F24", "Ghi thực tế trên bản in. Khối lượng dự kiến chưa được nghiệm thu.", alert)
    page.set_row(23, 28)
    choices("A25:C25", "Đại diện nhà thầu", "Người đề nghị", "Người ghi nhật ký", center)
    choices("D25:F25", "Đại diện bên kiểm tra", "Người tiếp nhận", "Người kiểm tra", center)
    for line in (26, 27, 28):
        page.set_row(line-1, 19)
    page.merge_range("A29:C29", "Ký, ghi rõ họ tên", center)
    page.merge_range("D29:F29", "Ký, ghi rõ họ tên", center)
    book.close()
    return out.getvalue()
