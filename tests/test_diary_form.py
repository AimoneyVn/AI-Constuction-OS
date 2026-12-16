from io import BytesIO
import unittest

from docx import Document
from pypdf import PdfReader

from src.modules.diary_form import diary_bytes


class Diary(unittest.TestCase):
    def test_scoped(self):
        event = dict(code="CV", kind="execution", period="2027-01-01", zone="Khu A",
                     ref="NK-a", quantity="1.250", personnel="Đội 1")
        project = dict(name="DEMO", rows=[dict(code="CV", unit="m²")],
                       diary=[dict(boq_code="CV", planned_date=d, planned_work="Xây tường")
                              for d in ("2027-01-01", "2027-01-02")],
                       events=[event, dict(event, zone="Khu B", ref="NK-b"),
                               dict(event, kind="acceptance", ref="EXCLUDE"),
                               dict(event, code="OTHER", ref="EXCLUDE")])
        for i in range(2):
            doc = Document(BytesIO(diary_bytes(project, i, "docx")))
            pdf = PdfReader(BytesIO(diary_bytes(project, i, "pdf")))
            self.assertEqual(len(pdf.pages), 1)
            for text in (pdf.pages[0].extract_text(), "\n".join(p.text for p in doc.paragraphs)):
                self.assertNotIn("EXCLUDE", text)
                for value in ("NK-a", "NK-b", "1.250 m²", "Đội 1", "Khu B"):
                    self.assertEqual(value in text, i == 0)
        project["diary"][0]["unplanned"] = True
        text = PdfReader(BytesIO(diary_bytes(project, 0, "pdf"))).pages[0].extract_text()
        self.assertIn("NGOÀI KẾ HOẠCH", text)
        self.assertNotIn("Công việc dự kiến", text)
        with self.assertRaises(ValueError):
            diary_bytes(project, -1, "pdf")
