import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from openpyxl import Workbook
from src.modules.boq_import import read_xlsx


class BOQLiteralTests(unittest.TestCase):
    def test_reject_formula_and_error_in_text_columns(self):
        for column in (1, 2, 3):
            for value in ("=1+1", "#DIV/0!"):
                with self.subTest(column=column, value=value), TemporaryDirectory() as folder:
                    path = Path(folder) / "demo.xlsx"
                    book = Workbook()
                    sheet = book.active
                    sheet.append(["code", "description", "unit", "quantity", "unit_price"])
                    sheet.append(["DEMO", "Synthetic", "m2", 1, 10])
                    sheet.cell(2, column, value)
                    book.save(path)
                    book.close()
                    with self.assertRaisesRegex(ValueError, "Formula or Excel error"):
                        read_xlsx(path)
