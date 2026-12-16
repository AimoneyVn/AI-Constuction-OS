"""Synthetic draft dossier export, with spreadsheet formula injection protection."""
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import os
import math
from decimal import Decimal


def _nested_decimal(value):
    if not isinstance(value, Decimal):
        raise TypeError(f"Unsupported nested value: {type(value).__name__}")
    if not value.is_finite():
        raise ValueError("Non-finite nested decimal")
    return str(value)


def _validate_cell_text(value, sheet, row, col):
    # openpyxl silently truncates strings longer than Excel's cell limit.
    if isinstance(value, str) and len(value.encode("utf-16-le")) // 2 > 32767:
        raise ValueError(f"Excel cell text exceeds 32767 UTF-16 units: {sheet}!R{row}C{col}")


def export_xlsx(dossier, path):
    from openpyxl import Workbook
    book = Workbook()
    book.remove(book.active)
    try:
        if all(dossier.get(k) for k in ("name", "register", "schedule", "diary")):
            _print_views(book, dossier)
        if "settlement" in dossier:
            summary = dossier["settlement"]
            dossier = dict(dossier, totals=[{k: v for k, v in summary.items() if k != "periods"}],
                           periods=summary["periods"])
        for key in ("register", "schedule", "diary", "documents", "finance", "events", "quality", "rows", "totals", "periods", "adjustments"):
            if key not in dossier:
                continue
            sheet = book.create_sheet(key)
            rows = dossier[key]
            headers = list(dict.fromkeys(k for row in rows for k in row))
            for col, header in enumerate(headers, 1):
                _validate_cell_text(header, key, 1, col)
                cell = sheet.cell(1, col, header)
                if isinstance(header, str):
                    cell.data_type = "s"
            for row_index, row in enumerate(rows, 2):
                for col, key_name in enumerate(headers, 1):
                    value = row.get(key_name)
                    if ((isinstance(value, float) and not math.isfinite(value)) or
                            (isinstance(value, Decimal) and not value.is_finite())):
                        raise ValueError(f"Non-finite Excel value: {key}!R{row_index}C{col}")
                    if isinstance(value, Decimal):
                        value = str(value)  # preserve exact decimal precision
                    elif isinstance(value, list) and all(isinstance(v, str) for v in value):
                        value = "\n".join(value)
                    elif isinstance(value, (dict, list)):
                        try:
                            value = json.dumps(value, ensure_ascii=False, allow_nan=False,
                                               default=_nested_decimal)
                        except ValueError as exc:
                            raise ValueError(f"Invalid nested Excel value: {key}!R{row_index}C{col}") from exc
                    _validate_cell_text(value, key, row_index, col)
                    cell = sheet.cell(row_index, col, value)
                    if isinstance(value, str):
                        cell.data_type = "s"
            sheet.freeze_panes = "A2"
        # Publish only a complete workbook; hard linking never replaces a target.
        destination = Path(path)
        staged_path = None
        try:
            with NamedTemporaryFile(dir=destination.parent, suffix=".xlsx.tmp",
                                    delete=False) as staged:
                staged_path = Path(staged.name)
                book.save(staged)
                staged.flush()
                os.fsync(staged.fileno())
            os.link(staged_path, destination)
        finally:
            if staged_path is not None:
                staged_path.unlink(missing_ok=True)
    finally:
        book.close()


def _print_views(book, project):
    """Add human-readable print views alongside the unchanged machine-readable tabs."""
    from datetime import date, timedelta
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.page import PageMargins

    def day(value):
        return date.fromisoformat(value) if isinstance(value, str) else value

    navy, teal = "123449", "00786B"
    colors = {color: PatternFill("solid", fgColor=color)
              for color in (navy, teal, "F0F6F7", "FFFFFF", "DBEDEB")}
    line = Side(style="thin", color="C6D6DA")
    grid = Border(bottom=line, right=line)
    face = Font(name="Arial", size=10, color=navy)
    label = Font(name="Arial", size=10, color="FFFFFF", bold=True)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)

    def put(sheet, r, col, value):
        if isinstance(value, Decimal):
            value = str(value)
        _validate_cell_text(value, sheet.title, r, col)
        cell = sheet.cell(r, col, value)
        if isinstance(value, str):
            cell.data_type = "s"
        elif isinstance(value, date):
            cell.number_format = "dd/mm/yyyy"
        return cell

    def view(name, title, note, headers, widths, records, height):
        sheet = book.create_sheet(name)
        sheet.sheet_view.showGridLines = False
        sheet.freeze_panes = "C5"
        sheet.sheet_properties.tabColor = teal
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.page_margins = PageMargins(left=.35, right=.35, top=.45, bottom=.55,
                                        header=.2, footer=.25)
        sheet.print_options.horizontalCentered = True
        sheet.print_title_rows = "1:4"
        sheet.oddFooter.left.text = "DỰ THẢO  /  CHƯA PHÊ DUYỆT"
        sheet.oddFooter.right.text = "&A    •    &P / &N"
        for col, width in enumerate(widths, 1):
            sheet.column_dimensions[get_column_letter(col)].width = width
        for r, text in enumerate((title, project["name"], note), 1):
            sheet.merge_cells(start_row=r, end_row=r, start_column=1, end_column=len(headers))
            cell = put(sheet, r, 1, text)
            cell.font = Font(name="Arial", bold=r != 3, size=15 if r == 1 else 10,
                             color="FFFFFF" if r == 1 else navy)
            cell.fill = colors[navy if r == 1 else "DBEDEB"]
            cell.alignment = left
            sheet.row_dimensions[r].height = 32 if r == 1 or len(text) > 100 else 21
        sheet.row_dimensions[4].height = 40
        for col, text in enumerate(headers, 1):
            cell = put(sheet, 4, col, text)
            cell.font, cell.fill, cell.alignment = label, colors[teal], center
        for r, values in enumerate(records, 5):
            lines = 1
            for col, value in enumerate(values, 1):
                bar = value is True
                cell = put(sheet, r, col, None if isinstance(value, bool) else value)
                cell.fill = colors[teal if bar else "F0F6F7" if r % 2 == 0 else "FFFFFF"]
                cell.font, cell.border = face, grid
                cell.alignment = left if widths[col - 1] >= 25 else center
                if isinstance(value, str):
                    capacity = max(1, int(widths[col - 1] * .82) - 2)
                    lines = max(lines, sum(max(1, math.ceil(len(s) / capacity))
                                           for s in value.split("\n")))
            sheet.row_dimensions[r].height = min(405, max(height, 15 * lines + 6))
        sheet.print_area = sheet.dimensions
        sheet.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{sheet.max_row}"

    register = project["register"]
    schedule = project["schedule"]
    start = day(schedule[0]["planned_start"])
    finish = day(schedule[-1]["planned_end"])
    stamp = f"{start:%d/%m/%Y} – {finish:%d/%m/%Y}"
    view("Danh mục", "01   /   DANH MỤC HỒ SƠ NGHIỆM THU",
         f"{len(register)} công việc    •    {stamp}    •    Mã phiếu và biên bản theo bộ dự thảo kế hoạch",
         ["STT", "Mã BOQ", "Công việc", "ĐVT", "KL dự kiến", "Phiếu yêu cầu", "Biên bản", "Ghi chú"],
         [9, 17, 39, 9, 16, 17, 17, 20],
         ((item["number"], item["boq_code"], item["work"], item["unit"], item["planned_quantity"],
           f"NT-{item['number']:04d}-1", f"NT-{item['number']:04d}-2", None) for item in register), 30)
    # Coarsen the time axis instead of allocating a column per calendar day.
    step = math.ceil(((finish - start).days + 1) / 12)
    ticks = [start + timedelta(days=i) for i in range(0, (finish - start).days + 1, step)]

    def bars():
        for item in schedule:
            first, last = day(item["planned_start"]), day(item["planned_end"])
            yield [item["boq_code"], item["work"], first, last, (last - first).days + 1,
                   *(t <= last and (first - t).days < step for t in ticks)]

    view("Tiến độ", "02   /   TIẾN ĐỘ THI CÔNG DỰ KIẾN",
         f"{stamp}    •    Mỗi cột bắt đầu từ ngày ghi trên đầu cột, tối đa {step} ngày. Ô xanh là thời gian dự kiến.",
         ["Mã BOQ", "Công việc", "Bắt đầu", "Kết thúc", "Ngày"] + [f"{t:%d/%m}\n{t:%Y}" for t in ticks],
         [16, 32, 15, 15, 10] + [9] * len(ticks), bars(), 29)
    view("Nhật ký", "03   /   NHẬT KÝ THI CÔNG",
         "Mẫu theo kế hoạch    •    Chỉ ghi thực tế khi có thông tin tại hiện trường và tài liệu đối chiếu.",
         ["Ngày dự kiến", "Mã BOQ", "Công việc dự kiến", "Vị trí", "Ngày và công việc thực tế", "KL / ĐVT",
          "Thời tiết", "Nhân lực", "Thiết bị", "Chứng từ"],
         [17, 16, 30, 12, 25, 12, 12, 12, 12, 14],
         ((day(item["planned_date"]), item["boq_code"], item["planned_work"], None, item.get("actual_work"),
           item.get("actual_quantity"), item.get("weather"), item.get("personnel"), item.get("equipment"),
           item.get("evidence_ref")) for item in project["diary"]), 58)
