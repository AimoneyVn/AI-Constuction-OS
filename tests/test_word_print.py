from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from docx import Document
from src.modules.dossier_docx import export_docx


class PrintTests(unittest.TestCase):
    def test_a4_breaks_and_writing_space(self):
        data = dict(status="draft", title="Dự thảo", planned_start="2026-01-05")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "form.docx"
            export_docx({"documents": [dict(data, document_id=str(i)) for i in range(3)]}, path)
            doc = Document(path)
            page = doc.sections[0]
            self.assertAlmostEqual(page.page_width.mm, 210, places=1)
            self.assertAlmostEqual(page.page_height.mm, 297, places=1)
            titles = [p for p in doc.paragraphs if p.text == "Dự thảo"]
            self.assertEqual([p.paragraph_format.page_break_before for p in titles], [False, True, True])
            text = "\n".join(p.text for p in doc.paragraphs)
            self.assertEqual(text.count("2026-01-05"), 3)
            self.assertEqual(text.count("Khối lượng nghiệm thu:\tCần bổ sung  \t"), 3)
            self.assertIn("NUMPAGES", page.footer.paragraphs[0]._p.xml)
