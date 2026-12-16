import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

from src.modules.dossier_docx import export_docx
from src.modules.dossier_pdf import export_pdf
from src.modules.dossier_pipeline import build_dossier
from src.modules.dossier_xlsx import export_xlsx
from src.modules.forms import apply_forms


class TemplateFieldTests(unittest.TestCase):
    def test_plan_and_request_readback(self):
        rows = [dict(code="A", description="Móng", unit="m³", quantity=2, unit_price=1)]
        project = build_dossier(rows, "HĐ", ["A"], date(2026, 1, 1), {"A": 1})
        project.update(name="Dự án mẫu", building="Nhà A", section="Hạng mục B",
                       contractor="Đơn vị C", package="Gói D",
                       templates=dict(request="Đề nghị mẫu", minutes="Biên bản mẫu"),
                       events=[dict(kind="request", code="A", ref="YC01", zone="K1",
                                    period="1", quantity="1")])
        apply_forms(project)
        apply_forms(project)
        values = dict(project_name=project["name"], building="Nhà A", section="Hạng mục B",
                      contractor="Đơn vị C", package="Gói D")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            export_docx(project, root / "draft.docx")
            export_pdf(project, root / "draft.pdf")
            export_xlsx(project, root / "draft.xlsx")
            word = "\n".join(p.text for p in Document(root / "draft.docx").paragraphs)
            pdf = "\n".join(page.extract_text() for page in PdfReader(root / "draft.pdf").pages)
            for text in (word, pdf):
                for value in values.values():
                    self.assertEqual(text.count(value), 3)
                self.assertEqual(text.count("Đề nghị mẫu"), 1)
                self.assertEqual(text.count("Biên bản mẫu"), 2)
                self.assertIn("YC01", text)
            book = load_workbook(root / "draft.xlsx")
            try:
                headers, *data = book["documents"].values
                records = [dict(zip(headers, row)) for row in data]
                self.assertEqual([r["title"] for r in records],
                                 ["Đề nghị mẫu", "Biên bản mẫu", "Biên bản mẫu"])
                for record in records:
                    self.assertIsNone(record["accepted_quantity"])
                    self.assertIsNone(record["actual_quantity"])
                    self.assertEqual({k: record[k] for k in values}, values)
            finally:
                book.close()
