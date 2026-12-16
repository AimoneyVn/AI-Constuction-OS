from datetime import date
from io import BytesIO
import unittest

from pypdf import PdfReader
from src.modules.dossier_pipeline import build_dossier
from src.modules.print_plan import plan_pdfs


class PlanPrint(unittest.TestCase):
    def test_rescheduled_multiday(self):
        rows = [dict(code=f"CV{i}", description="Xây tường", unit="m²", quantity=3,
                     unit_price=10, source_row=i+2) for i in range(21)]
        order = [r["code"] for r in reversed(rows)]
        p = build_dossier(rows, "HD", order, date(2027, 1, 4), dict.fromkeys(order, 2))
        docs = {name: PdfReader(BytesIO(data)) for name, data in plan_pdfs(dict(p, rows=rows, name="DEMO"))}
        self.assertEqual([len(d.pages) for d in docs.values()], [2, 2, 42])
        self.assertIn("NT-0021-2", docs["danh-muc.pdf"].pages[1].extract_text())
        self.assertIn("05/01/2027", docs["tien-do.pdf"].pages[0].extract_text())
        diary = docs["nhat-ky.pdf"]
        self.assertEqual(len(diary.outline), 42)
        self.assertIn("CV20", diary.pages[1].extract_text())
        self.assertIn("CV19", diary.pages[2].extract_text())
        self.assertIn("Ngày thực tế ____", diary.pages[2].extract_text())
