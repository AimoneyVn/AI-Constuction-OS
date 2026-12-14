import json
"""Synthetic draft dossier export, with spreadsheet formula injection protection."""
from datetime import date
from decimal import Decimal

def export_xlsx(dossier, path):
    from openpyxl import Workbook
    book = Workbook()
    book.remove(book.active)
    try:
        for key in ("register", "schedule", "diary", "documents", "finance", "events", "quality"):
            if key not in dossier:
                continue
            sheet = book.create_sheet(key)
            rows = dossier[key]
            headers = list(dict.fromkeys(k for row in rows for k in row))
            sheet.append(headers)
            for row in rows:
                for col, key_name in enumerate(headers, 1):
                    value = row.get(key_name)
                    if isinstance(value, Decimal):
                        value = str(value)  # preserve exact decimal precision
                    elif isinstance(value, dict) or (isinstance(value, list) and not all(isinstance(v, str) for v in value)):
                        value = json.dumps(value, ensure_ascii=False)
                    elif isinstance(value, list):
                        value = "\n".join(value)
                    cell = sheet.cell(sheet.max_row + 1 if col == 1 else sheet.max_row, col, value)
                    if isinstance(value, str):
                        cell.data_type = "s"
            sheet.freeze_panes = "A2"
        # Exclusive creation prevents replacing historical exports.
        with open(path, "xb") as output:
            book.save(output)
    finally:
        book.close()
