"""Synthetic draft dossier export, with spreadsheet formula injection protection."""
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
from decimal import Decimal

def export_xlsx(dossier, path):
    from openpyxl import Workbook
    book = Workbook()
    book.remove(book.active)
    try:
        for key in ("register", "schedule", "diary", "documents"):
            sheet = book.create_sheet(key)
            rows = dossier[key]
            headers = list(dict.fromkeys(k for row in rows for k in row))
            sheet.append(headers)
            for row_index, row in enumerate(rows, 2):
                for col, key_name in enumerate(headers, 1):
                    value = row.get(key_name)
                    if isinstance(value, Decimal):
                        value = str(value)  # preserve exact decimal precision
                    elif isinstance(value, list):
                        value = "\n".join(value)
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
