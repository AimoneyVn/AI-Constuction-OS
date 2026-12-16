from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from docx import Document
from openpyxl import load_workbook
from src.demo100 import export
from src.modules.boq_import import read_xlsx


class LargeSample(unittest.TestCase):
    def test_boq_and_contract(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            export(folder)
            path = folder / "BOQ-100.xlsx"
            rows = read_xlsx(path)
            self.assertEqual([row["code"] for row in rows], [f"CV{i:03d}" for i in range(1, 101)])
            self.assertEqual(len({r["description"] for r in rows}), 100)
            book = load_workbook(path, read_only=True)
            amounts = [r["quantity"] * r["unit_price"] for r in rows]
            self.assertEqual(amounts, [r[6] for r in list(book.active.values)[1:]])
            self.assertEqual(sum(amounts), 3272269500)
            book.close()
            document = Document(folder / "Hop-dong.docx")
            self.assertIn("3.272.269.500 VND", " ".join(p.text for p in document.paragraphs))
            with self.assertRaises(FileExistsError):
                export(folder)
