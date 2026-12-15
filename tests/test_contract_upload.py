import base64
from io import BytesIO
import os
import tempfile
import unittest
from unittest.mock import patch

from docx import Document
from fastapi.testclient import TestClient

from src.server import app


class ContractUploadTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, OS_USERS="{}", OS_DB=folder + "/site.db"))
        self.client = self.enterContext(TestClient(app))

    def test_no_silent_substitution(self):
        doc = Document()
        doc.add_paragraph("Thanh toán theo đợt")
        data = BytesIO()
        doc.save(data)
        payload = dict(name="DEMO", start="2026-01-01", days=2,
                       file=base64.b64encode(self.client.get("/demo.xlsx").content).decode(),
                       contract_docx=base64.b64encode(data.getvalue()).decode(),
                       contract="Thanh toán trước")
        result = self.client.post("/api", json=payload)
        self.assertEqual(result.status_code, 400)
        self.assertIn("không khớp", result.json()["error"])
        self.assertEqual(self.client.get("/api").json(), [])

    def test_bad_file_and_viewer(self):
        url = "/api/contract/preview"
        self.assertEqual(self.client.post(url, json={"content": "AAAA"}).status_code, 400)
        os.environ["OS_USERS"] = '{"demo":["viewer","test"]}'
        self.client.auth = ("demo", "test")
        self.assertEqual(self.client.post(url, json={"content": "AAAA"}).status_code, 403)
