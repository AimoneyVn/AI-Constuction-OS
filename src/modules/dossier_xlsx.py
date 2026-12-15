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
