from decimal import Decimal
from io import BytesIO
import unittest
from zipfile import ZipFile

from openpyxl import Workbook

from src.modules.boq_import import read_xlsx, validate_rows


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(code="Đá", description="Ốp", unit="m²", quantity=1234, unit_price=1)

    def test_equivalent_codes(self):
        for code in ("đA\u0301", "Đá\u200b"):
            with self.assertRaises(ValueError):
                validate_rows([self.row, dict(self.row, code=code)])

    def test_types(self):
        for field, value in [("unit", 3), ("unit", "123"), ("unit", "..."),
                             ("code", True), ("description", 1), ("quantity", "1_0")]:
            with self.assertRaises(ValueError):
                validate_rows([dict(self.row, **{field: value})])

    def test_numeric_xml_and_sparse_coordinates(self):
        book = Workbook()
        sheet = book.active
        sheet.append(list(self.row))
        for i, value in enumerate(self.row.values(), 1):
            sheet.cell(1048576, i, value)
        sheet["XFD1"] = "Ghi chú"
        original, modified = BytesIO(), BytesIO()
        book.save(original)
        book.close()
        literal = b"0.123456789012345678"
        with ZipFile(original) as src, ZipFile(modified, "w") as out:
            for name in src.namelist():
                data = src.read(name)
                if name.endswith("/sheet1.xml"):
                    data = data.replace(b"<v>1234</v>", b"<v>" + literal + b"</v>")
                out.writestr(name, data)
        result, = read_xlsx(modified, with_source=True)
        self.assertEqual(result["quantity"], Decimal(literal.decode()))
        self.assertEqual(result["source_row"], 1048576)
