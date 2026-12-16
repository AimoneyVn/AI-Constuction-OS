from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import load_workbook

from src.modules.dossier_pipeline import build_dossier
from src.modules.dossier_xlsx import export_xlsx


class PrintViews(unittest.TestCase):
    def test_100_jobs(self):
        rows = [dict(code=f"A{i:03}", description="=DEMO", unit="m²", quantity="2", unit_price="1")
                for i in range(100)]
        codes = [item["code"] for item in rows]
        p = build_dossier(rows, "HD", codes, date(2026, 12, 1), dict.fromkeys(codes, 1))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.xlsx"
            export_xlsx(dict(p, name="=DEMO"), path)
            book = load_workbook(path)
            for name in ("Danh mục", "Tiến độ", "Nhật ký"):
                ws = book[name]
                self.assertEqual(ws.max_row, 104)
                self.assertEqual(ws["A2"].data_type, "s")
                self.assertEqual(ws.page_setup.fitToWidth, 1)
                self.assertEqual(str(ws.page_setup.paperSize), ws.PAPERSIZE_A4)
            self.assertEqual(book["Danh mục"]["G104"].value, "NT-0100-2")
            self.assertEqual(book["Danh mục"]["C104"].data_type, "s")
            self.assertLessEqual(book["Tiến độ"].max_column, 17)
            for row in book["Tiến độ"].iter_rows(min_row=5, min_col=6):
                self.assertEqual(sum(c.fill.fgColor.rgb.endswith("00786B") for c in row), 1)
            self.assertIsNone(book["Nhật ký"]["F104"].value)
            self.assertEqual(book["register"].max_row, 101)
            book.close()
