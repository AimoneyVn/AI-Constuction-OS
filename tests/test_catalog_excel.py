from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

from src.catalog_excel import A, B, D, H, N, T, V, Y, generate
from src.demo_catalog import demo


def sample_template(path):
    w = Workbook()
    w.active.title = H
    for sheet in (Y, B, N, V):
        w.create_sheet(sheet)
    w[Y]["A15"] = '=IFERROR(INDEX(Danh_muc_HSNT!$E:$E,$I$3),"")'
    w[B]["A12"] = w[Y]["A15"].value
    w[B]["A6"] = '="Biên bản"'
    for r in (11, 12, 13):
        w[N][f"B{r}"] = '="Thời tiết"'
    w.save(path)


class ExcelCatalogTests(TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.src = self.folder / "BOQ.xlsx"
        self.tpl = self.folder / "Template.xlsx"
        self.dest = self.folder / "Out.xlsx"
        sample_template(self.tpl)
        demo(self.src)
        self.enterContext(patch("src.modules.ai_catalog._classify", return_value={}))

    def test_roundtrip(self):
        generate(self.src, self.tpl, self.dest)
        w = load_workbook(self.dest)
        self.assertEqual(w.sheetnames[:6], [D, Y, B, N, T, A])
        self.assertEqual(w[D].max_row, 14)
        self.assertEqual(w[D]["N8"].value, "Gộp")
        self.assertEqual(w[D]["O8"].value, "Khối A!3 • CT01\nKhối A!5 • CT02")
        self.assertEqual([w[D][f"N{i}"].value for i in (6, 11)], ["Tách", "Tách"])
        self.assertTrue(all(w[D][f"L{i}"].value == "Chờ" for i in range(6, 15)))
        self.assertIn("$I$28", w[Y]["A40"].value)
        self.assertIn("$I$50", w[B]["A59"].value)
        self.assertIn("Duyệt", w[T]["G6"].value)
        self.assertEqual(w[A]["H7"].value, "1200")
        self.assertIn("Nhat_ky_tinh", w[N]["A22"].value)
        with self.assertRaises(FileExistsError):
            generate(self.src, self.tpl, self.dest)
        raw = load_workbook(self.src)
        raw.active.append(["EX", "Sơn tường", "Sảnh", "m²", 6])
        raw.save(self.src)
        second = self.folder / "second.xlsx"
        generate(self.src, self.dest, second)
        w = load_workbook(second)
        self.assertIn("$E$15", w[Y]["A15"].value)
        self.assertEqual(len(w[Y].row_breaks.brk), 9)

    def test_model_text_cannot_run_as_formula(self):
        with patch(
            "src.catalog_excel.propose_catalog",
            return_value=[
                dict(
                    sources=[i],
                    title="=1+1",
                    kind="NTCV",
                    engine="Test",
                    reason="=1",
                    order=i,
                )
                for i in range(1, 10)
            ],
        ):
            generate(self.src, self.tpl, self.dest)
        s = load_workbook(self.dest)[D]
        self.assertEqual(s["E6"].data_type, "s")
        self.assertEqual(s["Q6"].data_type, "s")
