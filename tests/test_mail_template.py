from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn

from src.modules.mail_template import template_bytes


class MergeTemplate(TestCase):
    def test_unbound_merge_fields(self):
        data = template_bytes()
        doc = Document(BytesIO(data))
        self.assertAlmostEqual(doc.sections[0].page_width.mm, 210, places=1)
        self.assertAlmostEqual(doc.sections[0].page_height.mm, 297, places=1)
        self.assertIn("Chưa phê duyệt", doc.sections[0].footer.paragraphs[0].text)
        names = "MaCV CongViec DonVi KhoiLuongKH BatDauKH KetThucKH MaPhieu MaBienBan DuAn CongTrinh HangMuc NhaThau GoiThau".split()
        self.assertCountEqual([el.text.strip() for el in doc.element.iter(qn("w:instrText"))],
                              ["MERGEFIELD " + name for name in names])
        self.assertEqual([el.get(qn("w:fldCharType")) for el in doc.element.iter(qn("w:fldChar"))],
                         ["begin", "separate", "end"] * len(names))
        text = " ".join(p.text for p in doc.paragraphs)
        for name in names:
            self.assertIn(f"«{name}»", text)
        with ZipFile(BytesIO(data)) as archive:
            self.assertFalse(any("vba" in name.lower() for name in archive.namelist()))
            for name in archive.namelist():
                if name.endswith(".rels"):
                    self.assertNotIn(b'TargetMode="External"', archive.read(name))
