"""Validate imported BOQ rows; draft only, no approval."""
from decimal import Decimal, InvalidOperation

def validate_rows(rows):
    return _validate(enumerate(rows, 2))


def _validate(numbered_rows):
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


def _records(rows, columns):
    for number, cells in enumerate(rows, 2):
        if all(cell.value is None for cell in cells):
            continue
        record = {}
        for field, index in columns.items():
            cell = cells[index]
            if cell.data_type in ("e", "f", "b") or str(cell.value).lstrip().startswith("="):
                raise ValueError(f"Invalid {field} at row {number}")
            record[field] = cell.value
        yield number, record


def read_xlsx(path):
    """Read active sheet with unique Vietnamese or English first-row headers."""
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        rows = book.active.iter_rows()
        columns = _columns(cell.value for cell in next(rows, ()))
        return _validate(_records(rows, columns))
    finally:
        book.close()
