"""Synthetic draft dossier export, with spreadsheet formula injection protection."""
from pathlib import Path
from tempfile import TemporaryFile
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
        # Exclusive creation prevents replacing historical exports.
        # Stage serialization before publishing any destination file.
        with TemporaryFile() as staged:
            book.save(staged)
            staged.seek(0)
            from shutil import copyfileobj
            with open(path, "xb") as output:
                try:
                    copyfileobj(staged, output)
                    output.flush()
                    os.fsync(output.fileno())
                except BaseException:
                    output.close()
                    Path(path).unlink()
                    raise
    finally:
        book.close()
