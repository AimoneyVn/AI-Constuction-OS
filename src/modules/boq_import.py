"""Validate imported BOQ rows; draft only, no approval."""
from decimal import Decimal, InvalidOperation

def validate_rows(rows):
    """Return normalized rows or reject the entire batch."""
    result = []
    seen = set()
    for number, row in enumerate(rows, 2):
        if any(isinstance(row.get(key), bool) for key in ("code", "description", "unit", "quantity", "unit_price")):
            raise ValueError(f"Invalid boolean at row {number}")
        code = str(row.get("code") or "").strip()
        description = str(row.get("description") or "").strip()
        unit = str(row.get("unit") or "").strip()
        if not code or not description or not unit or code in seen:
            raise ValueError(f"Invalid or duplicate BOQ row {number}")
        try:
            quantity = Decimal(str(row.get("quantity")))
            price = Decimal(str(row.get("unit_price")))
        except InvalidOperation as exc:
            raise ValueError(f"Invalid number at row {number}") from exc
        if not quantity.is_finite() or not price.is_finite() or quantity <= 0 or price < 0:
            raise ValueError(f"Invalid quantity or price at row {number}")
        seen.add(code)
        result.append(dict(code=code, description=description, unit=unit,
                           quantity=quantity, unit_price=price))
    if not result:
        raise ValueError("Empty BOQ")
    return result

def read_xlsx(path):
    """Read a synthetic BOQ workbook with exact English column headers."""
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        sheet = book.active
        rows = sheet.iter_rows()
        expected = ("code", "description", "unit", "quantity", "unit_price")
        header = next(rows, ())
        if tuple(cell.value for cell in header) != expected:
            raise ValueError("Invalid BOQ headers")
        def literal_rows():
            for number, row in enumerate(rows, 2):
                if any(cell.data_type in ("f", "e") for cell in row):
                    raise ValueError(f"Formula or Excel error at row {number}")
                values = tuple(cell.value for cell in row)
                if any(value is not None for value in values):
                    yield dict(zip(expected, values))
        return validate_rows(literal_rows())
    finally:
        book.close()
