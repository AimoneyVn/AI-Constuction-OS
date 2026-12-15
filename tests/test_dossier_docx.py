import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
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

    def test_failed_save_and_publication_allow_retry(self):
        dossier = {"documents": [{"status": "draft", "title": "Synthetic"}]}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.docx"
            def broken_save(self, output):
                output.write(b"partial")
                raise OSError("synthetic save failure")
            for target, kwargs in (
                ("docx.document.Document.save", {"new": broken_save}),
                ("src.modules.dossier_docx.os.fsync", {"side_effect": OSError("sync")}),
                ("src.modules.dossier_docx.os.link", {"side_effect": OSError("link")}),
            ):
                with self.subTest(target=target), patch(target, **kwargs):
                    with self.assertRaises(OSError):
                        export_docx(dossier, path)
                    self.assertEqual(list(Path(folder).iterdir()), [])
            export_docx(dossier, path)
            self.assertIn("Synthetic", Document(path).paragraphs[0].text)

    def test_concurrent_publication_preserves_winner(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.docx"
            def publish(title):
                try:
                    export_docx({"documents": [{"status": "draft", "title": title}]}, path)
                    return title
                except FileExistsError:
                    return None
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(publish, ["Synthetic A", "Synthetic B"]))
            winners = [title for title in results if title is not None]
            self.assertEqual(len(winners), 1)
            self.assertEqual(Document(path).paragraphs[0].text, winners[0])
            self.assertEqual(list(Path(folder).iterdir()), [path])
            before = path.read_bytes()
            self.assertIsNone(publish("Synthetic C"))
            self.assertEqual(path.read_bytes(), before)

    def test_empty_or_non_draft_dossier_does_not_publish(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "draft.docx"
            draft = {"status": "draft", "title": "Synthetic"}
            for documents in ([], [draft, {"status": "approved", "title": "Synthetic"}]):
                with self.subTest(documents=documents):
                    with self.assertRaises(ValueError):
                        export_docx({"documents": documents}, path)
                    self.assertEqual(list(Path(folder).iterdir()), [])
            export_docx({"documents": [draft]}, path)
            self.assertEqual(Document(path).paragraphs[0].text, "Synthetic")
