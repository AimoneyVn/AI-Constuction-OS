from io import BytesIO
import unittest

from openpyxl import Workbook

from src.modules.boq_import import read_xlsx


class MappingTests(unittest.TestCase):
    def setUp(self):
        book = Workbook()
        self.addCleanup(book.close)
        self.sheet = book.create_sheet("Dự toán")
        self.sheet.append(["Bảng tổng hợp"])
        self.sheet.append(["A", "B", "C", "D", "E", "F"])
        self.sheet.append([1, "m2", "CT1", 50, "Sơn", 2])
        self.sheet.append([])
        self.sheet.append([2, "m2", "CT2", 60, "Trát", 3])
        self.mapping = dict(code=3, unit=2, description=5, quantity=6, unit_price=4)

    def read(self, **kwargs):
        stream = BytesIO()
        self.sheet.parent.save(stream)
        stream.seek(0)
        options = dict(sheet="Dự toán", header_row=2, mapping=self.mapping)
        return read_xlsx(stream, **(options | kwargs))

    def test_manual(self):
        rows = self.read(with_source=True)
        self.assertEqual([r["source_row"] for r in rows], [3, 5])
        self.assertEqual(rows[1]["source_sheet"], "Dự toán")
        self.assertEqual(rows[1]["code"], "CT2")
        self.assertEqual(rows[1]["unit_price"], 60)
        self.assertNotIn("source_row", self.read()[0])

    def test_options(self):
        for value in (True, 0, 7, 4, "3", 3.0, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.read(mapping=dict(self.mapping, code=value))
        for opts in [dict(sheet="X"), dict(mapping={}), dict(mapping=[]),
                     dict(mapping=dict(self.mapping, extra=1)), dict(header_row=True),
                     dict(header_row=0), dict(header_row=6), dict(header_row=4)]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                self.read(**opts)

    def test_auto_and_sparse(self):
        for field, column in self.mapping.items():
            self.sheet.cell(2, column).value = field
        self.assertEqual(self.read(mapping=None), self.read())
        self.sheet["F5"] = None
        with self.assertRaisesRegex(ValueError, "row 5"):
            self.read()
