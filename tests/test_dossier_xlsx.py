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

    def test_publication_failures_clean_staging(self):
        from unittest.mock import patch
        dossier = {key: [] for key in ("register", "schedule", "diary", "documents")}
        for operation in ("fsync", "link"):
            with self.subTest(operation=operation), TemporaryDirectory() as folder:
                path = Path(folder) / "draft.xlsx"
                with patch("src.modules.dossier_xlsx.os." + operation,
                           side_effect=OSError("synthetic failure")):
                    with self.assertRaises(OSError):
                        export_xlsx(dossier, path)
                self.assertEqual(list(Path(folder).iterdir()), [])

    def test_concurrent_publication_preserves_winner(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from unittest.mock import patch
        import os
        real_link = os.link
        barrier = Barrier(2)
        def synchronized_link(source, target):
            barrier.wait(timeout=10)
            real_link(source, target)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            def publish(value):
                dossier = {key: [{"value": value}] for key in
                           ("register", "schedule", "diary", "documents")}
                try:
                    export_xlsx(dossier, path)
                    return value
                except FileExistsError:
                    return None
            with patch("src.modules.dossier_xlsx.os.link", synchronized_link):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(publish, ["DEMO-A", "DEMO-B"]))
            winners = [value for value in results if value is not None]
            self.assertEqual(len(winners), 1)
            self.assertEqual(list(Path(folder).iterdir()), [path])
            book = load_workbook(path)
            try:
                for sheet in book:
                    self.assertEqual(sheet["A2"].value, winners[0])
            finally:
                book.close()

    def test_cell_text_limit_rejects_without_publication(self):
        for row in ({"value": "a" * 32768},
                    {"value": ["a" * 32767, "b"]},
                    {"value": "😀" * 16384},
                    {"a" * 32768: "value"}):
            with self.subTest(kind=len(next(iter(row)))), TemporaryDirectory() as folder:
                path = Path(folder) / "draft.xlsx"
                dossier = {key: [row] for key in
                           ("register", "schedule", "diary", "documents")}
                with self.assertRaisesRegex(ValueError, "32767"):
                    export_xlsx(dossier, path)
                self.assertEqual(list(Path(folder).iterdir()), [])
                original = b"synthetic historical file"
                path.write_bytes(original)
                with self.assertRaisesRegex(ValueError, "32767"):
                    export_xlsx(dossier, path)
                self.assertEqual(path.read_bytes(), original)

    def test_cell_text_limit_roundtrip(self):
        value = "ế" * 32765 + "😀"
        dossier = {key: [{"value": value}] for key in
                   ("register", "schedule", "diary", "documents")}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            export_xlsx(dossier, path)
            book = load_workbook(path)
            try:
                for sheet in book:
                    self.assertEqual(sheet["A2"].value, value)
            finally:
                book.close()

    def test_formula_like_headers_are_literal(self):
        headers = ["=1+1", "=HYPERLINK(\"https://example.invalid\",\"DEMO\")",
                   "#N/A", "+DEMO", "-DEMO", "@DEMO"]
        dossier = {key: [dict.fromkeys(headers, "DEMO")] for key in
                   ("register", "schedule", "diary", "documents")}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            export_xlsx(dossier, path)
            book = load_workbook(path)
            try:
                for sheet in book:
                    self.assertEqual([cell.value for cell in sheet[1]], headers)
                    self.assertTrue(all(cell.data_type == "s" for cell in sheet[1]))
                    self.assertEqual([cell.value for cell in sheet[2]],
                                     ["DEMO"] * len(headers))
            finally:
                book.close()

    def test_nonfinite_values_rejected_without_publication(self):
        from decimal import Decimal
        for value in (float("nan"), float("inf"), float("-inf"),
                      Decimal("NaN"), Decimal("sNaN"),
                      Decimal("Infinity"), Decimal("-Infinity")):
            with self.subTest(value=repr(value)), TemporaryDirectory() as folder:
                path = Path(folder) / "draft.xlsx"
                dossier = {key: [{"value": value}] for key in
                           ("register", "schedule", "diary", "documents")}
                with self.assertRaisesRegex(ValueError, "register!R2C1"):
                    export_xlsx(dossier, path)
                self.assertEqual(list(Path(folder).iterdir()), [])
                original = b"synthetic historical file"
                path.write_bytes(original)
                with self.assertRaises(ValueError):
                    export_xlsx(dossier, path)
                self.assertEqual(path.read_bytes(), original)
                self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_optional_sheets_nested_data(self):
        import json
        from decimal import Decimal
        amount = Decimal("12.345678901234567890")
        dossier = {
            "finance": [{"periods": [{"amount": amount, "ref": "Đợt 1"}]}],
            "events": [{"data": {"zone": "=A1", "qty": 0}}],
            "quality": [{"missing": ["Hồ sơ", "Bản vẽ"]}],
        }
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.xlsx"
            export_xlsx(dossier, path)
            book = load_workbook(path)
            try:
                self.assertEqual(book.sheetnames, list(dossier))
                self.assertEqual(json.loads(book["finance"]["A2"].value),
                                 [{"amount": str(amount), "ref": "Đợt 1"}])
                self.assertEqual(json.loads(book["events"]["A2"].value), dossier["events"][0]["data"])
                self.assertEqual(book["quality"]["A2"].value, "Hồ sơ\nBản vẽ")
            finally:
                book.close()
            for invalid in (float("nan"), Decimal("Infinity"), "a" * 32768):
                dossier["finance"][0]["periods"][0]["amount"] = invalid
                with self.assertRaisesRegex(ValueError, "finance!R2C1"):
                    export_xlsx(dossier, path)
