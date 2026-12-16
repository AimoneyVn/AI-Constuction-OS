import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader

from src.modules.dossier_pdf import export_pdf
from src.modules.dossier_pipeline import build_dossier


class PrintForms(unittest.TestCase):
    def test_print_pairs(self):
        rows = [dict(code=f"BT{i}", description="Thi công lớp bê tông lót móng khu nhà ở",
                     unit="m³", quantity="2.25", unit_price=100) for i in range(5)]
        codes = [r["code"] for r in rows]
        project = build_dossier(rows, "f" * 64, codes, date(2026, 1, 1), dict.fromkeys(codes, 2))
        project.update(name="DEMO • Thử hồ sơ dự thảo", building="Khối nhà A",
                       contractor="Nhà thầu giả lập", package="Phần thô", section="Móng")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "forms.pdf"
            export_pdf(project, path)
            pdf = PdfReader(path)
            self.assertEqual(len(pdf.outline), 10)
            self.assertEqual(pdf.get_destination_page_number(pdf.outline[-1]), 9)
            pages = pdf.pages
            self.assertEqual(len(pages), 10)
            for page, item in zip(pages, project["documents"]):
                self.assertAlmostEqual(float(page.mediabox.width), 595.28, places=1)
                text = page.extract_text()
                self.assertIn(item["document_id"], text)
                self.assertIn(item["boq_code"], text)
                self.assertIn("Đại diện các bên", text)
                self.assertIn("Chưa xác nhận", text)
