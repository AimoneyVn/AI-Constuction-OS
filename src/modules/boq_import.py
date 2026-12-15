"""Validate imported BOQ rows; draft only, no approval."""
from decimal import Decimal, InvalidOperation

def validate_rows(rows):
    return _validate(enumerate(rows, 2))


def _validate(numbered_rows, source_sheet=None):
    """Return normalized rows or reject the entire batch."""
    result = []
    seen = set()
    for number, row in numbered_rows:
        code = str(row.get("code") or "").strip()
        description = str(row.get("description") or "").strip()
        unit = str(row.get("unit") or "").strip()
        if not code or not description or not unit or code.casefold() in seen:
            raise ValueError(f"Invalid or duplicate BOQ row {number}")
        try:
            quantity = Decimal(str(row.get("quantity")))
            price = Decimal(str(row.get("unit_price")))
        except InvalidOperation as exc:
            raise ValueError(f"Invalid number at row {number}") from exc
        if not quantity.is_finite() or not price.is_finite() or quantity <= 0 or price < 0:
            raise ValueError(f"Invalid quantity or price at row {number}")
        seen.add(code.casefold())
        result.append(dict(code=code, description=description, unit=unit,
                           quantity=quantity, unit_price=price))
        if source_sheet is not None:
            result[-1].update(source_sheet=source_sheet, source_row=number)
    if not result:
        raise ValueError("Empty BOQ")
    return result


_HEADERS = {
    "code": ("mã", "mã hiệu", "mã công việc", "mã hiệu công tác", "mã công tác"),
    "description": ("mô tả", "tên công việc", "nội dung công việc", "tên công tác", "diễn giải"),
    "unit": ("đvt", "đơn vị", "đơn vị tính"),
    "quantity": ("khối lượng", "kl", "số lượng"),
    "unit_price": ("đơn giá", "đơn giá (vnđ)", "đơn giá (đồng)", "unit price"),
}


def _columns(header):
    from unicodedata import normalize

    columns = {}
    for index, value in enumerate(header):
        label = " ".join(normalize("NFC", str(value)).casefold().split())
        for field, aliases in _HEADERS.items():
            if label == field or label in aliases:
                if field in columns:
                    raise ValueError(f"Duplicate BOQ header: {field}")
                columns[field] = index
    missing = _HEADERS.keys() - columns.keys()
    if missing:
        raise ValueError("Invalid BOQ headers: " + ", ".join(sorted(missing)))
    return columns


def _records(rows, columns, start):
    for number, cells in enumerate(rows, start):
        if all(cell.value is None for cell in cells):
            continue
        record = {}
        for field, index in columns.items():
            if index >= len(cells):
                raise ValueError(f"Missing {field} at row {number}")
            cell = cells[index]
            if cell.data_type in ("e", "f", "b") or str(cell.value).lstrip().startswith("="):
                raise ValueError(f"Invalid {field} at row {number}")
            record[field] = cell.value
        yield number, record


def _manual_columns(mapping, width):
    if (not isinstance(mapping, dict) or mapping.keys() != _HEADERS.keys()
            or any(type(i) is not int or not 1 <= i <= width for i in mapping.values())
            or len(set(mapping.values())) != len(mapping)):
        raise ValueError("Cần ánh xạ đủ năm cột BOQ khác nhau trong phạm vi bảng")
    return {field: index - 1 for field, index in mapping.items()}


def read_xlsx(path, *, sheet=None, header_row=1, mapping=None, with_source=False):
    """Select a sheet by name. Row and manual column numbers are one-based."""
    from openpyxl import load_workbook

    if type(header_row) is not int or not 1 <= header_row <= 1048576:
        raise ValueError("Số dòng tiêu đề không hợp lệ")
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        if sheet is not None and (not isinstance(sheet, str) or sheet not in book.sheetnames):
            raise ValueError("Không tìm thấy trang tính BOQ")
        selected = book.active if sheet is None else book[sheet]
        if selected not in book.worksheets:
            raise ValueError("Trang tính BOQ không hợp lệ")
        rows = selected.iter_rows(min_row=header_row)
        header = next(rows, ())
        if not any(cell.value is not None for cell in header):
            raise ValueError("Không tìm thấy dòng tiêu đề BOQ")
        columns = (_columns(cell.value for cell in header) if mapping is None
                   else _manual_columns(mapping, len(header)))
        return _validate(_records(rows, columns, header_row + 1),
                         selected.title if with_source else None)
    finally:
        book.close()
