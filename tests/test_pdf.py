import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader

from src.modules.dossier_pdf import export_pdf
from src.modules.dossier_pipeline import build_dossier


class PdfTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "demo.pdf"
        rows = [dict(code="A", description="Đổ bê tông <A> & B", unit="m³",
                     quantity="1.25", unit_price=2)]
        self.data = build_dossier(rows, "HĐ-DEMO", ["A"], date(2026, 1, 1), {"A": 1})

    def test_roundtrip(self):
        export_pdf(self.data, self.path)
        pages = PdfReader(self.path).pages
        self.assertEqual(len(pages), 2)
        for number, page in enumerate(pages, 1):
            text = page.extract_text()
            for phrase in ("DỰ THẢO", "CHƯA PHÊ DUYỆT", "Đổ bê tông <A> & B",
                           "Khối lượng kế hoạch: 1.25", "Khối lượng thực hiện: Cần bổ sung",
                           "Chưa xác nhận", f"NT-0001-{number}"):
                self.assertIn(phrase, text)
            fonts = page["/Resources"]["/Font"]
            self.assertTrue(any("/FontFile2" in fonts[key]["/FontDescriptor"]
                                for key in fonts if "/FontDescriptor" in fonts[key]))
        original = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            export_pdf(self.data, self.path)
        self.assertEqual(original, self.path.read_bytes())

    def test_reject_mixed_status_before_writing(self):
        self.data["documents"][-1]["status"] = "signed"
        with self.assertRaises(ValueError):
            export_pdf(self.data, self.path)
        self.assertFalse(self.path.exists())
