"""Validate imported BOQ rows; draft only, no approval."""
from decimal import Decimal, InvalidOperation
from unicodedata import category, normalize
import re


def _identifier(value, number):
    if type(value) not in (str, int, Decimal):
        raise ValueError(f"Invalid code at row {number}")
    code = normalize("NFC", str(value).strip())
    if not code or any(category(c).startswith("C") for c in code):
        raise ValueError(f"Invalid code at row {number}")
    return code


def validate_rows(rows):
    return _validate(enumerate(rows, 2))


def _validate(numbered_rows, source_sheet=None):
    """Return normalized rows or reject the entire batch."""
    result = []
    seen = set()
    for number, row in numbered_rows:
        code = _identifier(row.get("code"), number)
        key = normalize("NFKC", code).casefold()
        if not isinstance(row.get("description"), str) or not isinstance(row.get("unit"), str):
            raise ValueError(f"Invalid description or unit at row {number}")
        description = row["description"].strip()
        unit = normalize("NFC", row["unit"].strip())
        if (not any(c.isalpha() or c in "%‰" for c in unit)
                or any(category(c).startswith("C") for c in unit)
                or unit.startswith("=")):
            raise ValueError(f"Invalid unit at row {number}")
        if not description or key in seen:
            raise ValueError(f"Invalid or duplicate BOQ row {number}")
        for field in ("quantity", "unit_price"):
            value = row.get(field)
            if type(value) not in (int, float, Decimal, str) or not re.fullmatch(
                    r"[+-]?(?:[0-9]+[.]?[0-9]*|[.][0-9]+)(?:[eE][+-]?[0-9]+)?", str(value).strip()):
                raise ValueError(f"Invalid {field} at row {number}")
        try:
            quantity = Decimal(str(row.get("quantity")))
            price = Decimal(str(row.get("unit_price")))
        except InvalidOperation as exc:
            raise ValueError(f"Invalid number at row {number}") from exc
        if not quantity.is_finite() or not price.is_finite() or quantity <= 0 or price < 0:
            raise ValueError(f"Invalid quantity or price at row {number}")
        seen.add(key)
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
    "unit_price": ("đơn giá", "đơn giá (vnđ)", "đơn giá (vnd)", "đơn giá (đồng)", "unit price"),
}


def _columns(header):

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


def _sparse_rows(selected, source, header_row):
    # Pinned openpyxl 3.1.5: iterate physical rows without expanding gaps or
    # trusting worksheet dimensions. Keep the XML literal for numeric cells.
    from openpyxl.worksheet._reader import WorkSheetParser, VALUE_TAG

    class ExactParser(WorkSheetParser):
        def parse_cell(self, element):
            cell = super().parse_cell(element)
            if cell["data_type"] == "n" and cell["value"] is not None:
                cell["value"] = Decimal(element.findtext(VALUE_TAG))
            return cell

    book = selected.parent
    parser = ExactParser(source, selected._shared_strings, epoch=book.epoch,
                         date_formats=book._date_formats,
                         timedelta_formats=book._timedelta_formats)
    previous = total = 0
    for number, cells in parser.parse():
        total += len(cells)
        if total > 250000:
            raise ValueError("Trang BOQ vượt giới hạn 250.000 ô")
        if not previous < number <= 1048576:
            raise ValueError("Thứ tự dòng Excel không hợp lệ")
        previous = number
        if number < header_row:
            continue
        indexed = {}
        for cell in cells:
            index = cell["column"] - 1
            if cell["row"] != number or not 0 <= index < 16384 or index in indexed:
                raise ValueError(f"Invalid cell at row {number}")
            indexed[index] = cell
        yield number, indexed


def _records(rows, columns):
    for number, cells in rows:
        if all(cell["value"] is None for cell in cells.values()):
            continue
        record = {}
        for field, index in columns.items():
            if index not in cells:
                raise ValueError(f"Missing {field} at row {number}")
            cell = cells[index]
            if cell["data_type"] not in ("n", "s") or str(cell["value"]).lstrip().startswith("="):
                raise ValueError(f"Invalid {field} at row {number}")
            record[field] = cell["value"]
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
        with selected._get_source() as source:
            rows = _sparse_rows(selected, source, header_row)
            empty: dict[int, dict] = {}
            number, header = next(rows, (None, empty))
            if number != header_row or not any(c["value"] is not None for c in header.values()):
                raise ValueError("Không tìm thấy dòng tiêu đề BOQ")
            width = max(header) + 1
            if mapping is None:
                columns = _columns(header.get(i, {}).get("value") for i in range(width))
            else:
                columns = _manual_columns(mapping, width)
            return _validate(_records(rows, columns), selected.title if with_source else None)
    except (InvalidOperation, IndexError, OverflowError) as exc:
        raise ValueError("Dữ liệu ô Excel không hợp lệ") from exc
    finally:
        book.close()
