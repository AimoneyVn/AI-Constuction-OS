from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from openpyxl import Workbook

from src.modules.catalog_input import read_catalog


class CatalogInputTests(TestCase):
    def test_multiple_tables_and_uncached_formulas(self):
        book = Workbook()
        book.active.append(["Bìa"])
        sheet = book.create_sheet("Gói A")
        sheet.append(["Dự toán"])
        sheet.append(["Mã hiệu", "Tên\ncông việc", "ĐVT", "Khối lượng", "Khu vực"])
        sheet.append(["I", "Phần móng"])
        sheet.append(["BT", "Bê tông", "m³", "=20+3", "A"])
        sheet.append(["", "Tổng cộng", "", 23])
        sheet = book.create_sheet("B")
        sheet.append(["NOI DUNG", "KL"])
        sheet.append(["Thép", 0])
        sheet.append(["Mô tả", "KL", "Khối lượng"])
        sheet.append(["Sai", 1, 2])
        with TemporaryDirectory() as tmp:
            for suffix in (".xlsx", ".xlsm"):
                p = Path(tmp) / ("test" + suffix)
                book.save(p)
                rows, warnings = read_catalog(p)
                self.assertEqual([r["description"] for r in rows], ["Bê tông", "Thép"])
                self.assertEqual(rows[0], dict(id=1, code="BT", description="Bê tông",
                                 unit="m³", quantity="", zone="A", sheet="Gói A", row=4))
                self.assertEqual((rows[1]["id"], rows[1]["quantity"]), (2, "0"))
                for text in ("trùng cột", "công thức", "không đọc", "thiếu mã"):
                    self.assertIn(text, " ".join(warnings))

    def test_legacy(self):
        import xlwt
        book = xlwt.Workbook()
        for name in ("A", "B"):
            sheet = book.add_sheet(name)
            for col, (header, value) in enumerate(zip(["Tên công tác", "Đơn vị"], ["Lắp", "m"])):
                sheet.write(0, col, header)
                sheet.write(1, col, value)
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "demo.xls"
            book.save(str(p))
            rows, warnings = read_catalog(p)
            self.assertEqual([r["sheet"] for r in rows], ["A", "B"])
            self.assertTrue(warnings)
