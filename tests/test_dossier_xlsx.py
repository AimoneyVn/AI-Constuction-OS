import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from src.modules.dossier_pipeline import build_dossier
from src.modules.dossier_xlsx import export_xlsx

try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None

@unittest.skipIf(load_workbook is None, "openpyxl required")
class ExportTests(unittest.TestCase):
    def test_roundtrip_and_no_overwrite(self):
        rows = [dict(code="DEMO", description="=1+1", unit="m2",
                     quantity="1.234567890123456789", unit_price="2")]
        dossier = build_dossier(rows, "DEMO", ["DEMO"], date(2026,1,1), {"DEMO":1})
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            export_xlsx(dossier, path)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                export_xlsx(dossier, path)
            self.assertEqual(path.read_bytes(), original)
            book = load_workbook(path)
            try:
                self.assertEqual(book.sheetnames, ["register","schedule","diary","documents"])
                sheet = book["documents"]
                cols = {c.value:c.column for c in sheet[1]}
                self.assertEqual(sheet.cell(2,cols["work"]).data_type,"s")
                self.assertEqual(sheet.cell(2,cols["work"]).value,"=1+1")
                self.assertEqual(sheet.cell(2,cols["planned_quantity"]).value,"1.234567890123456789")
                self.assertIsNone(sheet.cell(2,cols["accepted_quantity"]).value)
                self.assertEqual(sheet.max_row,3)
            finally:
                book.close()

    def test_sparse_rows_across_all_sheets(self):
        dossier = {key: [{"a": None, "b": "first"}, {"a": "second", "b": None},
                         {"a": None, "b": "third"}]
                   for key in ("register", "schedule", "diary", "documents")}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            export_xlsx(dossier, path)
            book = load_workbook(path)
            try:
                for sheet in book:
                    self.assertEqual(list(sheet.values),
                                     [("a", "b"), (None, "first"),
                                      ("second", None), (None, "third")])
            finally:
                book.close()

    def test_failed_serialization_leaves_no_destination(self):
        from unittest.mock import patch
        dossier = {key: [] for key in ("register", "schedule", "diary", "documents")}
        def fail(book, stream):
            stream.write(b"partial")
            raise OSError("synthetic failure")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            with patch("openpyxl.Workbook.save", fail):
                with self.assertRaises(OSError):
                    export_xlsx(dossier, path)
            self.assertFalse(path.exists())
            export_xlsx(dossier, path)
            self.assertTrue(path.exists())
