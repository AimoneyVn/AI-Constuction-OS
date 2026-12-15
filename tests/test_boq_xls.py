from decimal import Decimal
from io import BytesIO
import unittest

import xlwt

from src.modules.boq_import import read_xls


def workbook(*rows):
    book = xlwt.Workbook()
    book.add_sheet("Giới thiệu")
    sheet = book.add_sheet("Dự toán")
    for i, row in enumerate([["Mã", "Tên công việc", "ĐVT", "KL", "Đơn giá (VND)"], *rows], 1):
        for j, value in enumerate(row):
            sheet.write(i, j, value)
    stream = BytesIO()
    book.save(stream)
    stream.seek(0)
    return stream


class TestLegacyBOQ(unittest.TestCase):
    def read(self, *rows, **kwargs):
        return read_xls(workbook(*rows), sheet="Dự toán", header_row=2, with_source=True, **kwargs)

    def test_trace(self):
        first, second = self.read(["001", "Xây tường", "m²", 1.25, 100], [],
                                  [2, "Sơn", "m²", "1.234567890123456789", 200])
        self.assertEqual(first, dict(code="001", description="Xây tường", unit="m²",
                                     quantity=Decimal("1.25"), unit_price=Decimal("100"),
                                     source_sheet="Dự toán", source_row=3))
        self.assertEqual(second["quantity"], Decimal("1.234567890123456789"))
        self.assertEqual((second["source_row"], second["code"]), (5, "2"))

    def test_manual(self):
        row, = self.read(["A", "Sơn", "m²", 90, 2], mapping=dict(
            code=1, description=2, unit=3, quantity=5, unit_price=4))
        self.assertEqual(row["quantity"], 2)

    def test_reject(self):
        for price in [None, True, xlwt.Formula("1+2"), -1, "NaN"]:
            with self.subTest(price=price), self.assertRaises(ValueError):
                self.read(["A", "Sơn", "m²", 1, price])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.read(["A", "Sơn", "m²", 1, 1], ["a", "Trát", "m²", 1, 1])
        with self.assertRaises(ValueError):
            read_xls(BytesIO(workbook().read()[:300]))
