import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from pypdf import PdfReader

from src.modules.project_report import export_report
from src.server import app


class ReportPages(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, OS_DB=str(self.folder / "demo.db"), OS_USERS="{}"))
        with TestClient(app) as client:
            self.project = client.post("/api/demo", json={}, headers={"Idempotency-Key": "demo"}).raise_for_status().json()

    def render(self):
        export_report(self.project, self.folder)
        return [page.extract_text() for page in PdfReader(self.folder / "so-cong-trinh.pdf").pages]

    def test_records_and_totals_are_not_split(self):
        for index, event in enumerate(self.project["events"], 1):
            event["notes"] = f"DEMO end {index:02d}"
        pages = self.render()
        for index, event in enumerate(self.project["events"], 1):
            self.assertTrue(any(f"#{index} ·" in p and event["notes"] in p for p in pages), index)
        self.assertTrue(any("Quyết toán dự thảo" in p and "Số dư 650000.0" in p for p in pages))

    def test_oversized_record_can_still_flow(self):
        self.project["events"][0]["notes"] = "DEMO line\n" * 110 + "DEMO end"
        text = "".join(self.render())
        self.assertEqual(text.count("DEMO line"), 110)
        self.assertIn("DEMO end", text)
        self.assertIn("Số dư 650000.0", text)
