"""Read-only BOQ proposals. Never evaluate macros or trust cached formulas."""
import re
from pathlib import Path
from unicodedata import normalize
from zipfile import ZipFile

from .boq_import import _HEADERS, _sparse_rows, _xls_rows


def _label(value):
    text = normalize("NFD", value.casefold().replace("đ", "d"))
    return " ".join(re.findall("[a-z0-9]+", re.sub(r"[\u0300-\u036f]", "", text)))


_EXTRA = {
    "description": ("tên công việc xây dựng", "nội dung", "tên công tác xây dựng",
                    "tên công tác / diễn giải khối lượng", "nội dung công tác",
                    "công việc", "danh mục công việc", "tên công tác xây lắp",
                    "tên công việc / diễn giải khối lượng", "tên công việc mời thầu"),
    "unit": ("đv", "đ.v.t", "đv tính"),
    "code": ("mã hiệu đơn giá", "mã đơn giá", "mã cv", "mã hiệu định mức"),
    "quantity": ("qty", "khối lượng hợp đồng", "khối lượng mời thầu",
                 "khối lượng dự toán", "khối lượng thiết kế"),
    "zone": ("vị trí", "khu vực", "hạng mục", "địa điểm", "location"),
}
_FIELDS = {_label(name): field for field, aliases in _EXTRA.items()
           for name in (field, *_HEADERS.get(field, ()), *aliases)}
_NAMES = dict(code="mã", description="tên công việc", unit="đơn vị",
              quantity="khối lượng", zone="vị trí")


def _collect(sheet, source, rows, warnings):
    columns = {}
    start = len(rows)
    for number, cells in source:
        where = f"{sheet}!{number}"
        values = {i: str(c["value"]).strip() for i, c in cells.items()
                  if c["value"] is not None and str(c["value"]).strip()}
        if not values:
            continue
        header: dict[str, int] = {}
        duplicates = set()
        for i, text in values.items():
            field = _FIELDS.get(_label(text))
            if field:
                if field in header:
                    duplicates.add(field)
                header[field] = i
        if "description" in header and {"quantity", "unit"} & header.keys():
            columns = header
            if duplicates:
                warnings.append(f"{where}: trùng cột {', '.join(sorted(duplicates))}, bỏ qua bảng")
                columns = {}
            continue
        if not columns:
            continue
        record = dict.fromkeys(_EXTRA, "")
        for field, index in columns.items():
            if index not in values:
                continue
            if cells[index]["data_type"] not in ("n", "s") or values[index].startswith("="):
                warnings.append(f"{where}: bỏ qua công thức hoặc ô lỗi ở cột {_NAMES[field]}")
                continue
            record[field] = values[index]
        label = _label(record["description"])
        if (not label or not any(record[k] for k in ("unit", "quantity"))
                or label in {"tong", "cong", "tong cong", "tong gia tri", "thanh tien"}
                or label.startswith(("tong cong ", "cong hang muc ", "tong gia tri "))):
            warnings.append(f"{where}: bỏ qua dòng thiếu tên, tiêu đề nhóm hoặc dòng tổng")
            continue
        missing = [_NAMES[k] for k in ("code", "unit", "quantity", "zone") if not record[k]]
        if missing:
            warnings.append(f"{where}: thiếu {', '.join(missing)}")
        rows.append(dict(record, id=len(rows) + 1, sheet=sheet, row=number))
    if len(rows) == start:
        warnings.append(f"{sheet}: không đọc được dòng công việc nào")


def read_catalog(path: Path) -> tuple[list[dict], list[str]]:
    """Collect candidates across sheets, retaining physical source row numbers."""
    rows: list[dict] = []
    warnings: list[str] = []
    extension = path.suffix.lower()
    if extension in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        with ZipFile(path) as archive:
            if sum(info.file_size for info in archive.infolist()) > 128 * 1024 * 1024:
                raise ValueError("Dung lượng sau giải nén vượt 128 MiB")
        book = load_workbook(path, read_only=True, keep_links=False, keep_vba=False)
        try:
            for sheet in book.worksheets:
                with sheet._get_source() as stream:
                    _collect(sheet.title, _sparse_rows(sheet, stream, 1), rows, warnings)
        finally:
            book.close()
    elif extension == ".xls":
        import xlrd
        with xlrd.open_workbook(str(path), on_demand=True, ragged_rows=True) as legacy:
            if legacy.biff_version != 80:
                raise ValueError("Chỉ hỗ trợ XLS Excel 97–2003")
            for name in legacy.sheet_names():
                _collect(name, _xls_rows(legacy, legacy.sheet_by_name(name), 1), rows, warnings)
    else:
        raise ValueError("Cần tệp XLS, XLSX hoặc XLSM")
    return rows, warnings
