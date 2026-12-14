import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from src.modules.boq_import import read_xlsx
try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

@unittest.skipIf(Workbook is None, "openpyxl not installed")
class ExcelBOQTests(unittest.TestCase):
    def test_import_and_invalid_header(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "demo.xlsx"
            book = Workbook()
            sheet = book.active
            sheet.append(["code", "description", "unit", "quantity", "unit_price"])
            sheet.append(["DEMO-01", "Synthetic", "m2", 12, 100])
            book.save(path)
            self.assertEqual(read_xlsx(path)[0]["code"], "DEMO-01")
            sheet["A1"] = "wrong"
            book.save(path)
            with self.assertRaises(ValueError):
                read_xlsx(path)
            book.close()
