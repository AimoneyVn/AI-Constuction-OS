import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from src import catalog_launcher as app


class LauncherTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.boq = self.folder / "Dự toán.xlsm"
        self.template = self.folder / "HSNT.xlsx"
        for path in (self.boq, self.template):
            path.write_bytes(b"original")
        self.generate = Mock(side_effect=lambda b, t, d: d.write_bytes(b"result"))
        self.enterContext(patch.dict(sys.modules, {"src.catalog_excel": Mock(generate=self.generate)}))
        self.notify = self.enterContext(patch.object(app, "notify"))
        self.enterContext(patch.object(sys, "argv", ["LapDanhMuc.exe"]))

    def test_repeat_does_not_replace(self):
        with patch.object(app, "datetime") as clock:
            clock.now.return_value.strftime.return_value = "demo"
            first = app.create(self.boq, self.template)
            first.write_bytes(b"edited")
            second = app.create(self.boq, self.template)
        self.assertEqual(first.read_bytes(), b"edited")
        self.assertEqual(second.read_bytes(), b"result")
        self.assertEqual(self.template.read_bytes(), b"original")

    def test_dialog_cancel(self):
        with patch.object(app, "choose", side_effect=[self.boq, None]):
            app.main()
        self.generate.assert_not_called()
        self.notify.assert_not_called()

    def test_open_result(self):
        with patch.object(app, "choose", side_effect=[self.boq, self.template]), \
                patch.object(sys, "platform", "win32"), patch.object(app.os, "startfile", create=True) as start:
            app.main()
        start.assert_called_once_with(str(next(self.folder.glob("DanhMuc*.xlsx"))))
        self.notify.assert_called_once()

    def test_cli_invalid_template_leaves_no_output(self):
        self.generate.side_effect = ValueError("Mẫu lỗi")
        sys.argv.extend(map(str, (self.boq, self.template)))
        with self.assertRaises(SystemExit):
            app.main()
        self.assertIn("Mẫu lỗi", self.notify.call_args.args[0])
        self.assertCountEqual(self.folder.iterdir(), [self.boq, self.template])
