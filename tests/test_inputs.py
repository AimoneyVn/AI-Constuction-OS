from decimal import Decimal
from io import BytesIO
import unittest

from openpyxl import Workbook

from src.modules.boq_import import read_xlsx
from src.modules.contract import analyze


class InputTests(unittest.TestCase):
    def setUp(self):
        self.book = Workbook()
        self.addCleanup(self.book.close)
        self.sheet = self.book.active
        self.sheet.append(["STT", "ĐVT", "Mã hiệu", "Đơn giá", "Tên công việc", " KHỐI\nLƯỢNG "])
        self.sheet.append([1, "m²", " CT1 ", 23, "Sơn", 1.25])

    def read(self):
        stream = BytesIO()
        self.book.save(stream)
        stream.seek(0)
        return read_xlsx(stream)

    def test_vietnamese(self):
        self.assertEqual(self.read(), [dict(code="CT1", unit="m²", description="Sơn",
                                            quantity=Decimal("1.25"), unit_price=Decimal(23))])

    def test_ambiguous(self):
        self.sheet["G1"] = "quantity"
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.read()

    def test_duplicate_after_blank(self):
        self.sheet.append([])
        self.sheet.append([2, "m²", "ct1", 23, "Sơn", 5])
        with self.assertRaisesRegex(ValueError, "row 4"):
            self.read()

    def test_invalid(self):
        for cell, value in [("C2", "=1+2"), ("F2", "abc"), ("B2", None), ("E2", "#REF!")]:
            original = self.sheet[cell].value
            self.sheet[cell] = value
            with self.assertRaises(ValueError):
                self.read()
            self.sheet[cell] = original

    def test_quotes(self):
        quote = "  Không THANH TOÁN trước nghiệm thu."
        self.assertEqual(analyze("Đề mục\n\n" + quote), [
            dict(line=3, topic=topic, quote=quote) for topic in ("Thanh toán", "Nghiệm thu")
        ])
        self.assertEqual(analyze("Chưa có thông tin"), [])
