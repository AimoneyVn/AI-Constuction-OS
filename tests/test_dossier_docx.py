import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import date
from src.modules.dossier_pipeline import build_dossier
from src.modules.dossier_docx import export_docx
try:
    from docx import Document
except ImportError:
    Document = None

@unittest.skipIf(Document is None, "python-docx not installed")
class WordTests(unittest.TestCase):
    def test_roundtrip(self):
        rows = [dict(code="A", description="Synthetic", unit="m2", quantity=1, unit_price=2)]
        dossier = build_dossier(rows, "DEMO", ["A"], date(2026,1,1), {"A":1})
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.docx"
            export_docx(dossier, path)
            text = "\n".join(p.text for p in Document(path).paragraphs)
            self.assertIn("NT-0001-1", text)
            self.assertIn("NT-0001-2", text)
            self.assertIn("Chưa xác nhận", text)
            with self.assertRaises(FileExistsError):
                export_docx(dossier, path)
