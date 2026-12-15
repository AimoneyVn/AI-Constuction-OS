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

    def test_reject_formula_and_error_in_numeric_columns(self):
        for column in (4, 5):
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

    def test_valid_vietnamese_literal_rows(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "demo.xlsx"
            book = Workbook()
            sheet = book.active
            sheet.append(["code", "description", "unit", "quantity", "unit_price"])
            sheet.append(["DEMO", "Bê tông giả lập", "m3", 2.5, 0])
            book.save(path)
            book.close()
            rows = read_xlsx(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["description"], "Bê tông giả lập")
            self.assertEqual(str(rows[0]["quantity"]), "2.5")
            self.assertEqual(rows[0]["unit_price"], 0)

    def test_reject_boolean_cells(self):
        for column in range(1, 6):
            with self.subTest(column=column), TemporaryDirectory() as folder:
                path = Path(folder) / "demo.xlsx"
                book = Workbook()
                sheet = book.active
                sheet.append(["code", "description", "unit", "quantity", "unit_price"])
                sheet.append(["DEMO", "Synthetic", "m2", 1, 10])
                sheet.cell(2, column, True)
                book.save(path)
                book.close()
                with self.assertRaisesRegex(ValueError, "Invalid boolean"):
                    read_xlsx(path)
