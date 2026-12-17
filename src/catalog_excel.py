"""Build a private Excel review workbook using a local V51/V52 form layout."""

from collections import Counter
from copy import copy
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.pagebreak import Break, RowBreak

from src.modules.ai_catalog import propose_catalog
from src.modules.catalog_input import read_catalog
from src.modules.catalog_stage import predict_stage

D = "Danh_muc_HSNT"
Y = "Yeu_cau_nghiem_thu"
B = "Bien_ban_nghiem_thu"
N = "Nhat_ky_thi_cong"
T = "Tien_do_thi_cong"
H = "Huong_dan"
V = "Du_lieu_hang_ngay"
A = "Du_toan"
NAVY, GREEN, LIGHT, GOLD = "16324B", "00695C", "E7F3F1", "FFF0C8"


def put(cell, value, bg="FFFFFF", fg=NAVY, bold=False, size=11):
    cell.value = value
    if isinstance(value, str):
        cell.data_type = "s"  # BOQ and model values are always literal text
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.font = Font(name="Calibri", size=size, color=fg, bold=bold)
    cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    return cell


def banner(s, r, start, end, text, bg=NAVY, size=11):
    if end > start:
        s.merge_cells(start_row=r, end_row=r, start_column=start, end_column=end)
    s.row_dimensions[r].height = 32
    return put(s.cell(r, start), text, bg, "FFFFFF", True, size)


def jump(c, sheet, address="A1"):
    c.hyperlink = Hyperlink(
        ref=c.coordinate, location=f"'{sheet}'!{address}", display=str(c.value)
    )


def grid(s, widths, labels, header=5):
    s.sheet_view.showGridLines = False
    s.sheet_view.zoomScale = 80
    s.sheet_properties.tabColor = GREEN
    for i, width in enumerate(widths, 1):
        s.column_dimensions[letter(i)].width = width
    for i, label in enumerate(labels.split("|"), 1):
        put(s.cell(header, i), label, GREEN, "FFFFFF", True)
    s.row_dimensions[header].height = 36
    s.freeze_panes = f"B{header + 1}"


def choices(s, cells, options):
    dv = DataValidation(
        type="list",
        formula1=f'"{options}"',
        allow_blank=True,
        showErrorMessage=True,
        error="Chọn giá trị trong danh sách",
    )
    s.add_data_validation(dv)
    dv.add(cells)


def ranked(rows, proposals):
    by_id = {r["id"]: r for r in rows}
    if {i for p in proposals for i in p["sources"]} != set(by_id):
        raise ValueError("Thiếu liên kết nguồn. Không xuất danh mục.")
    for p in proposals:
        src = [by_id[i] for i in p["sources"]]
        if len({(r["sheet"], r["zone"]) for r in src}) != 1:
            raise ValueError("Đề xuất gộp khác phạm vi")
        rank, stage, _ = predict_stage(p["title"])
        if p["kind"] == "NTVL":
            rank, stage = 1, "Vật liệu đầu vào"
        if "bê tông lót" in p["title"].casefold():
            rank, stage = 3, "Nền móng"
        if p["kind"] == "NTCV" and rank == 1:
            rank, stage = 0, "Cần phân loại"
        if (
            stage in ("Cốt thép", "Ống âm", "Chống thấm")
            and "che khuất" not in p["reason"]
        ):
            p["reason"] += " Kiểm tra trước khi che khuất."
        p["rank"] = rank or 99
        p["stage"] = stage
        p["rows"] = src
    return sorted(proposals, key=lambda p: (p["rank"], p["order"]))


def source_sheet(s, rows, warnings, proposals):
    grid(
        s,
        [10, 23, 12, 18, 52, 22, 12, 16, 21, 44],
        "ID|Trang dự toán|Dòng|Mã gốc|Công việc gốc|Vị trí|Đơn vị|KL dự toán|STT đề xuất|Cảnh báo nhập • xem bên dưới",
    )
    banner(
        s,
        1,
        1,
        9,
        "01    /    NGUỒN DỰ TOÁN     •     Giá trị gốc theo từng dòng",
        NAVY,
        15,
    )
    jump(banner(s, 1, 10, 10, "Về danh mục", GREEN), D)
    banner(
        s,
        2,
        1,
        10,
        "KL dự toán chỉ để đối chiếu. Không cộng khi gộp, không nhân khi tách. Nguồn là ảnh chụp dữ liệu tại lần nhập.",
        GREEN,
    )
    banner(
        s,
        3,
        1,
        10,
        f"{len(rows)} dòng nhận diện • {len(warnings)} cảnh báo. Danh sách cảnh báo cột J độc lập với số dòng ở bên trái.",
    )
    banner(
        s,
        4,
        1,
        10,
        "Đổi dự toán: chạy lại LapDanhMuc.exe với dự toán mới và mẫu này. Kết quả lưu thành tệp mới.",
    )
    links: dict[int, list[str]] = {}
    for j, p in enumerate(proposals, 1):
        for idx in p["sources"]:
            links.setdefault(idx, []).append(str(j))
    for n, row in enumerate(rows, 6):
        for i, key in enumerate(
            ("id", "sheet", "row", "code", "description", "zone", "unit", "quantity"), 1
        ):
            put(s.cell(n, i), row[key], LIGHT if n % 2 else "FFFFFF")
        put(s.cell(n, 9), ", ".join(links[row["id"]]), LIGHT)
        s.row_dimensions[n].height = 48
    for n, issue in enumerate(warnings, 6):
        put(s.cell(n, 10), issue, GOLD)
        s.row_dimensions[n].height = 54


def catalog(s, proposals, warnings):
    last = len(proposals) + 5
    grid(
        s,
        [8, 18, 12, 17, 45, 10, 15, 11, 11, 22, 9, 14, 21, 14, 32, 22, 52, 25, 12, 13],
        "STT|Vị trí|Loại|Số hiệu|Đầu việc nghiệm thu • sửa được|Số ngày|Ngày NT|Từ giờ|Đến giờ|Người yêu cầu|In (x)|Duyệt đề xuất|Kiểm tra|Xử lý|Dòng nguồn|Bước dự kiến|Vì sao đề xuất|Phương pháp|Trang in|Dòng đầu",
    )
    banner(s, 1, 1, 5, "HSNT    /    DANH MỤC NGHIỆM THU     •     V52", NAVY, 15)
    for a, b, text, target in [
        (6, 7, "Dự toán", A),
        (8, 9, "Phiếu", Y),
        (10, 10, "Biên bản", B),
        (11, 12, "Nhật ký", N),
        (13, 13, "Tiến độ", T),
        (14, 15, "Thông tin dự án", H),
    ]:
        jump(banner(s, 1, a, b, text, GREEN), target)
    banner(
        s,
        2,
        1,
        13,
        f"{len(proposals)} đề xuất • {len(warnings)} cảnh báo nhập ở Du_toan. Xem nguồn và lý do tại N:R. Sửa ô vàng, chọn Duyệt ở L để đưa vào tiến độ và nhật ký.",
    )
    banner(
        s,
        3,
        1,
        13,
        "In dự thảo: điền vị trí, ngày, giờ và người yêu cầu. Đánh x ở K. Mở Phiếu hoặc Biên bản → Ctrl+P → in từ trang 1 đến số hiện bên dưới. Tối đa 10 việc/lượt.",
        GREEN,
    )
    banner(s, 4, 1, 5, "")
    s["A4"] = (
        f'=IF(COUNTIF(K6:K{last},"x")<>COUNT(S6:S{last}),"Kiểm tra cột M • Có lựa chọn chưa đủ dữ liệu",'
        f'IF(COUNT(S6:S{last})>10,"Chọn tối đa 10 dòng",IF(COUNT(S6:S{last})=0,"Chưa chọn in","In trang 1 đến "&COUNT(S6:S{last})&" trên mỗi mẫu")))'
    )
    banner(
        s,
        4,
        6,
        13,
        "Duyệt danh mục không xác nhận kết quả nghiệm thu. Không in toàn bộ sổ.",
        NAVY,
    )
    counts = Counter(i for p in proposals for i in p["sources"])
    for r, p in enumerate(proposals, 6):
        src = p["rows"]
        action = (
            "Gộp" if len(src) > 1 else "Tách" if counts[src[0]["id"]] > 1 else "Giữ"
        )
        sources = "\n".join(f"{x['sheet']}!{x['row']} • {x['code']}" for x in src)
        values = [
            r - 5,
            src[0]["zone"],
            p["kind"],
            None,
            p["title"],
            None,
            None,
            None,
            None,
            None,
            None,
            "Chờ",
            None,
            action,
            sources,
            p["stage"],
            p["reason"],
            p["engine"],
            None,
            src[0]["id"],
        ]
        for j, v in enumerate(values, 1):
            put(
                s.cell(r, j),
                v,
                GOLD
                if j in (2, 3, 5, 6, 7, 8, 9, 10, 11, 12)
                else LIGHT
                if r % 2
                else "FFFFFF",
                GREEN if j == 14 else NAVY,
                j in (1, 14),
            )
        s[f"D{r}"] = f'=A{r}&"/"&C{r}'
        s[f"G{r}"].number_format = "dd/mm/yyyy"
        for k in "HI":
            s[f"{k}{r}"].number_format = "hh:mm"
        s[f"M{r}"] = (
            f'=IF(L{r}<>"Duyệt","Chưa duyệt",IF(OR(TRIM(B{r})="",TRIM(E{r})="",AND(C{r}<>"NTCV",C{r}<>"NTVL")),"Kiểm tra tên / vị trí",'
            f'IF(OR(NOT(ISNUMBER(G{r})),G{r}<1),"Thiếu ngày",IF(OR(NOT(ISNUMBER(H{r})),NOT(ISNUMBER(I{r})),H{r}<0,I{r}>=1,H{r}>=I{r}),'
            f'"Kiểm tra giờ",IF(TRIM(J{r})="","Thiếu người yêu cầu",IF(LEN(E{r})>145,"Rút gọn tên in","Đủ trường in"))))))'
        )
        s[f"S{r}"] = f'=IF(AND(K{r}="x",M{r}="Đủ trường in"),COUNT(S$5:S{r - 1})+1,"")'
        s.row_dimensions[r].height = max(66, 24 * len(src))
    choices(s, f"C6:C{last}", "NTCV,NTVL")
    choices(s, f"L6:L{last}", "Chờ,Duyệt,Bỏ")
    choices(s, f"K6:K{last}", "x")
    s.auto_filter.ref = f"A5:T{last}"
    s.print_area = f"A1:M{last}"
    s.page_setup.orientation = "landscape"
    s.sheet_properties.pageSetUpPr.fitToPage = True
    s.page_setup.fitToWidth = 1
    s.page_setup.fitToHeight = 0
    s.print_title_rows = "1:5"
    s.column_dimensions["T"].hidden = True
    s.freeze_panes = "B6"


def setup_print(s, area, scale):
    s.print_area = area
    s.page_setup.paperSize = "9"
    s.page_setup.orientation = "portrait"
    s.sheet_properties.pageSetUpPr.fitToPage = False
    s.page_setup.scale = scale
    s.page_margins.top = 0.48
    s.page_margins.bottom = 0.62
    s.page_margins.footer = 0.24
    s.page_setup.id = None
    s.row_breaks = RowBreak()
    s.oddFooter.center.text = "DỰ THẢO   •   CHƯA PHÊ DUYỆT"
    s.oddFooter.center.size = 9
    s.sheet_view.showGridLines = False
    s.sheet_view.view = "normal"


def paired(s, height, last):
    # V52 can itself serve as the next template. Retain only the first page.
    for block in list(s.merged_cells.ranges):
        if block.min_row > height:
            s.unmerge_cells(str(block))
    if s.max_row > height:
        s.delete_rows(height + 1, s.max_row - height)
    for r in range(1, height + 1):
        for c in range(9, 13):
            s.cell(r, c).value = None
            s.cell(r, c).hyperlink = None
    blocks = list(s.merged_cells.ranges)
    setup_print(s, f"A1:H{height * 10}", 86 if height == 25 else 72)
    selected = f"{D}!$S$6:$S${last}"
    marks = f"{D}!$K$6:$K${last}"
    s.column_dimensions["I"].width = 24
    s.sheet_properties.tabColor = "285F94"
    for cells in s.iter_rows(min_row=1, max_row=height, max_col=8):
        for c in cells:
            if c.data_type == "f":
                c.value = re.sub(
                    r"Danh_muc_HSNT!\$([A-K])(?:\$1)?:\$\1(?:\$\d+)?",
                    lambda m: f"{D}!${m[1]}$1:${m[1]}${last}",
                    c.value,
                )
    if height == 25:
        s["A6"] = (
            '=IF(ISNUMBER($I$3),"PHIẾU YÊU CẦU NGHIỆM THU","CHƯA CHỌN • KHÔNG IN")'
        )
        s["A13"] = (
            f'=IF(ISNUMBER($I$3),IF(INDEX(Danh_muc_HSNT!C1:C{last},$I$3)="NTVL",Huong_dan!B36,Huong_dan!B37),"")'
        )
    else:
        s["A6"] = s["A6"].value.replace(
            "CHƯA CHỌN ĐÚNG SỐ HIỆU", "CHƯA CHỌN • KHÔNG IN"
        )
    s.sheet_view.topLeftCell = "A1"
    for page in range(10):
        off = page * height
        if page:
            s.row_breaks.append(Break(id=off))
            for r in range(1, height + 1):
                s.row_dimensions[r + off].height = s.row_dimensions[r].height or 15
                for j in range(1, 9):
                    src, dest = s.cell(r, j), s.cell(r + off, j)
                    dest._style = copy(src._style)
                    val = src.value
                    if src.data_type == "f":
                        val = re.sub(
                            r"\$I\$([23])\b",
                            lambda m: "$I$" + str(off + int(m[1])),
                            val,
                        )
                        val = re.sub(
                            r"(?<![!\w$])(A23|B30)\b",
                            lambda m: m[1][0] + str(off + int(m[1][1:])),
                            val,
                        )
                    dest.value = val
            for block in blocks:
                s.merge_cells(
                    start_row=off + block.min_row,
                    end_row=off + block.max_row,
                    start_column=block.min_col,
                    end_column=block.max_col,
                )
        jump(put(s[f"I{off + 1}"], f"← Danh mục • {page + 1}", LIGHT, GREEN, True), D)
        s[f"I{off + 3}"] = (
            f'=IFERROR(IF(AND(COUNT({selected})<=10,COUNT({selected})=COUNTIF({marks},"x")),'
            f'MATCH({page + 1},{selected},0)+5,""),"")'
        )
        s[f"I{off + 2}"] = (
            f'=IF(ISNUMBER(I{off + 3}),INDEX({D}!D1:D{last},I{off + 3}),"")'
        )
        for rr in (2, 3):
            s[f"I{off + rr}"].number_format = ";;;"
        if height == 25:
            s[f"A{off + 6}"] = (
                f'=IF(ISNUMBER(I{off + 3}),"PHIẾU YÊU CẦU NGHIỆM THU","CHƯA CHỌN • KHÔNG IN")'
            )


def schedule(t, last):
    grid(
        t,
        [10, 20, 23, 50, 12, 16, 16] + [5] * 31,
        "STT|Số hiệu|Khu vực|Công việc|Số ngày|Bắt đầu|Kết thúc",
    )
    banner(t, 1, 1, 7, "TIẾN ĐỘ DỰ KIẾN   /   Theo các đầu việc đã duyệt", NAVY, 15)
    jump(banner(t, 2, 1, 2, "← Danh mục", GREEN), D)
    banner(
        t,
        2,
        3,
        7,
        "Ngày bắt đầu = ngày NT − số ngày + 1. Tính cả ngày nghỉ, cần đối chiếu thực tế.",
    )
    banner(t, 3, 1, 2, "Đầu kỳ 31 ngày", GREEN)
    t["C3"] = f'=IF(COUNT(F6:F{last})=0,"",MIN(F6:F{last}))'
    t["C3"].number_format = "dd/mm/yyyy"
    from openpyxl.formatting.rule import FormulaRule

    for j in range(8, 39):
        c = put(t.cell(5, j), None, LIGHT, GREEN, True)
        c.value = f'=IF($C$3="","",$C$3+{j - 8})'
        c.number_format = "dd"
        c.alignment = Alignment(horizontal="center")
    for r in range(6, last + 1):
        t.row_dimensions[r].height = 39
        for j, k in enumerate("ADB EFG".replace(" ", ""), 1):
            c = put(t.cell(r, j if j < 6 else 7), None, LIGHT if r % 2 else "FFFFFF")
            c.value = f'=IF(OR({D}!L{r}<>"Duyệt",{D}!{k}{r}=""),"",{D}!{k}{r})'
        t[f"F{r}"] = f'=IF(AND(ISNUMBER(G{r}),ISNUMBER(E{r}),E{r}>0),G{r}-E{r}+1,"")'
        for k in "FG":
            t[f"{k}{r}"].number_format = "dd/mm/yyyy"
    t.conditional_formatting.add(
        f"H6:AL{last}",
        FormulaRule(
            formula=["AND(ISNUMBER($F6),H$5>=$F6,H$5<=$G6)"],
            fill=PatternFill("solid", fgColor=GREEN),
        ),
    )
    t.print_area = f"A1:AL{last}"
    t.page_setup.orientation = "landscape"
    t.sheet_properties.pageSetUpPr.fitToPage = True
    t.page_setup.fitToWidth = 1
    t.page_setup.fitToHeight = 0
    t.print_title_rows = "1:5"


def diary(n, helper, last):
    n["J7"].hyperlink = None
    n["J7"] = None
    n["I7"] = "Ngày xem"
    n["I8"] = f'=IFERROR(INDEX({D}!G6:G{last},MATCH(1,{D}!S6:S{last},0)),"")'
    n["C18"] = (
        '=IF(AND(ISNUMBER(I8),COUNTIF(Du_lieu_hang_ngay!B2:B150,I8)=1),IFERROR("Nhân công: "&IF(INDEX(Du_lieu_hang_ngay!F2:F150,MATCH(I8,Du_lieu_hang_ngay!B2:B150,0))="","cần bổ sung",INDEX(Du_lieu_hang_ngay!F2:F150,MATCH(I8,Du_lieu_hang_ngay!B2:B150,0))&" người"),"Cần bổ sung"),"Kiểm tra ngày và nhân công")'
    )
    for k in ("B11", "B12", "B13"):
        if "COUNTIF(" in str(n[k].value):
            continue
        n[k] = (
            f'=IF(AND(ISNUMBER(I8),COUNTIF(Du_lieu_hang_ngay!B2:B150,I8)=1),{n[k].value[1:].replace("$B:$F", "$B$2:$F$150")},"Chưa có ngày duy nhất")'
        )
    n["I8"].number_format = "dd/mm/yyyy"
    jump(put(n["I10"], "← Danh mục", LIGHT, GREEN, True), D)
    n.column_dimensions["I"].width = 26
    n["I12"] = "Đổi ngày tại I8"
    n["I13"] = "Mặc định: dòng in đầu"
    n["E8"] = '=IF(ISNUMBER(I8),TEXT(I8,"dd/mm/yyyy"),"Chọn ngày ở I8")'
    for addr in ("F11", "F12", "F13", "C19"):
        n[addr] = "Cần đối chiếu"
    helper.sheet_state = "hidden"
    for r in range(6, last + 1):
        for k, cond in [
            ("A", f"AND(ISNUMBER({T}!F{r}),{T}!F{r}<={N}!$I$8,{T}!G{r}>={N}!$I$8)"),
            ("B", f'AND({D}!G{r}={N}!$I$8,{D}!C{r}="NTVL")'),
            ("C", f'AND({D}!G{r}={N}!$I$8,{D}!C{r}="NTCV")'),
        ]:
            prev = f"{k}{r - 1}"
            helper[f"{k}{r}"] = (
                f'={prev}&IF(AND(ISNUMBER({N}!$I$8),{D}!L{r}="Duyệt",{cond}),'
                f'IF({prev}="","",CHAR(10))&{D}!B{r}&" • "&{D}!E{r}&" ("&{D}!D{r}&")","")'
            )
    for addr, k in (("A22", "A"), ("A26", "B"), ("A29", "C")):
        x = f"{helper.title}!{k}{last}"
        n[addr] = (
            f'=IFERROR(IF({x}="","—",IF(LEN({x})>310,"Quá dài • lọc danh mục theo ngày để kiểm tra",{x})),"Kiểm tra danh mục")'
        )
    n.sheet_properties.pageSetUpPr.fitToPage = True
    n.page_setup.fitToHeight = 1
    n.page_setup.fitToWidth = 1


def generate(boq: Path, template: Path, dest: Path):
    rows, warnings = read_catalog(boq)
    if not rows:
        raise ValueError(
            "Không tìm thấy công việc. Cần cột Tên công việc, ĐVT hoặc Khối lượng."
        )
    proposals = ranked(rows, propose_catalog(rows))
    if not proposals or len(proposals) > 5000:
        raise ValueError("Cần từ 1 đến 5000 đề xuất. Chia theo gói nếu vượt giới hạn.")
    with ZipFile(template) as archive:
        if sum(i.file_size for i in archive.infolist()) > 128 * 1024 * 1024:
            raise ValueError("Mẫu quá lớn.")
    w = load_workbook(template, keep_links=False)
    if not {H, Y, B, N, V}.issubset(w.sheetnames) or "$I$3" not in str(
        w[Y]["A15"].value
    ):
        raise ValueError("Cần mẫu HSNT-V51-Excel.xlsx hoặc mẫu V52 do ứng dụng tạo.")
    for s in list(w):
        if s.title not in (H, Y, B, N, V):
            del w[s.title]
        else:
            s.sheet_view.tabSelected = False
    w.defined_names.clear()
    h = w[H]
    h["A2"] = "HSNT V52 • CẤU HÌNH"
    h["A3"] = (
        "Tạo bản mới từ một dự toán bằng LapDanhMuc.exe. Tệp nguồn được giữ nguyên."
    )
    h["A6"] = "Chỉ duyệt đề xuất sau khi đối chiếu mã nguồn và phạm vi."
    h["A7"] = "Nhập thông tin gói thầu, hợp đồng và đại diện bên dưới."
    h["A8"] = "Duyệt ở cột L, đánh x ở K của Danh_muc_HSNT để chọn in."
    h["A9"] = "Nhật ký mặc định theo ngày của dòng in đầu tiên. Có thể đổi ngày tại I8."
    h["A11"] = (
        "Không sắp xếp riêng một cột. Khi đổi nguồn, tạo tệp mới và duyệt lại từng đề xuất."
    )
    h["A10"] = "Kiểm tra trường thiếu và dàn trang trước khi in."
    h["A26"].hyperlink = None
    jump(put(h["A26"], "← Về danh mục", LIGHT, GREEN, True), D)
    for r in range(15, 25):
        h[f"B{r}"] = None
    h["B36"] = "Kính đề nghị kiểm tra hồ sơ và vật liệu đầu vào theo phạm vi dưới đây."
    h["B37"] = "Kính đề nghị kiểm tra công việc tại hiện trường theo phạm vi dưới đây."
    for i in range(38, 42):
        h[f"B{i}"] = "Chờ kiểm tra thực tế"
    h["B44"] = (
        "- Căn cứ hợp đồng: ........................................................"
    )
    for r in range(2, 151):
        for k in "BCDEFG":
            w[V][f"{k}{r}"] = None
    w[V]["B1"] = "Ngày (nhập từ sổ)"
    for r in range(2, 151):
        w[V][f"B{r}"].number_format = "dd/mm/yyyy"
    for name in (D, Y, B, N, T, A, V, H, "Nhat_ky_tinh"):
        if name not in w.sheetnames:
            w.create_sheet(name)
    for i, name in enumerate((D, Y, B, N, T, A, V, H, "Nhat_ky_tinh")):
        w.move_sheet(name, i - w.sheetnames.index(name))
    for sh in (w[V], w[H], w[A]):
        sh.sheet_properties.pageSetUpPr.fitToPage = True
        sh.page_setup.fitToHeight = 0
        sh.page_setup.fitToWidth = 1
        sh.page_setup.orientation = "landscape"
    w.active = 0
    w[D].sheet_view.tabSelected = True
    w.views[0].firstSheet = 0
    catalog(w[D], proposals, warnings)
    source_sheet(w[A], rows, warnings, proposals)
    last = len(proposals) + 5
    paired(w[Y], 25, last)
    paired(w[B], 47, last)
    schedule(w[T], last)
    diary(w[N], w["Nhat_ky_tinh"], last)
    w.calculation.fullCalcOnLoad = True
    w.calculation.calcMode = "auto"
    buffer = BytesIO()
    w.save(buffer)
    with dest.open("xb") as output:
        output.write(buffer.getvalue())
