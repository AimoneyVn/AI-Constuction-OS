import base64
import json
import os
import secrets
import tempfile
import unittest
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader

from src.server import app


class Pilot(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, OS_DB=folder.name + "/pilot.db", OS_USERS="{}")
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        sample = self.client.get("/demo.xlsx").content
        self.data = dict(file=base64.b64encode(sample).decode(), name="Mẫu",
                         contract="Thanh toán theo xác nhận", days=2, start="2026-01-01")

    def test_originals_and_rollback(self):
        from src import store
        import hashlib
        import sqlite3
        p = self.client.post("/api", json=self.data).json()
        self.client.post("/api", json=self.data)
        self.assertEqual(self.client.get("/api/1/files/" + p["boq_sha256"]).content,
                         base64.b64decode(self.data["file"]))
        pdf = self.client.get("/api/1/preview").content
        digest = hashlib.sha256(pdf).hexdigest()
        event = dict(kind="asbuilt", code="BT01", ref="HC", zone="A", period="v1",
                     attachment=dict(name="Bản vẽ.pdf", content=base64.b64encode(pdf).decode()))
        for bad in (dict(code="other"), dict(attachment=dict(name="../a.pdf", content="AAAA")),
                    dict(attachment=dict(name="a.png", content=event["attachment"]["content"]))):
            self.assertEqual(self.client.post("/api/1", json=event | bad).status_code, 400)
        with self.assertRaises(KeyError):
            store.source(1, digest)
        result = self.client.post("/api/1", json=event).json()
        self.assertNotIn("content", result["events"][0]["attachment"])
        self.assertEqual(result["quality"][0]["versions"][0]["attachment"]["sha256"], digest)
        self.assertEqual(self.client.get("/api/2/files/" + digest).status_code, 404)
        self.assertEqual(self.client.get("/api/1/files/" + digest).content, pdf)
        with sqlite3.connect(os.environ["OS_DB"]) as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM source_files")
        os.environ["OS_USERS"] = json.dumps({"A": ["viewer", "test", [2]]})
        self.client.auth = ("A", "test")
        self.assertEqual(self.client.get("/api/1/files/" + digest).status_code, 404)

    def test_adjustment_audit(self):
        self.client.post("/api", json=self.data)
        item = dict(category="advance", amount="-100.25", period="K1", ref="T1", confirmed=False)
        path = "/api/1/adjustments"
        self.assertEqual(self.client.post(path, json=item).status_code, 400)
        item["confirmed"] = True
        self.assertEqual(self.client.post(path, json=item).json()["settlement"]["balance"], "-100.25")
        self.assertEqual(self.client.post(path, json=item).status_code, 400)
        self.assertEqual(len(self.client.get("/api/1/history").json()), 2)
        with ZipFile(BytesIO(self.client.get("/api/1/zip").content)) as archive:
            book = load_workbook(BytesIO(archive.read("du-thao.xlsx")))
            pdf = PdfReader(BytesIO(archive.read("so-cong-trinh.pdf")))
            word = Document(BytesIO(archive.read("so-cong-trinh.docx")))
            for text in ("-100.25", "T1", "Quyết toán dự thảo"):
                self.assertIn(text, " ".join(page.extract_text() for page in pdf.pages))
                self.assertTrue(any(text in para.text for para in word.paragraphs))
            self.assertIn("-100.25", [cell.value for cell in book["totals"][2]])
            self.assertEqual(book["adjustments"].max_row, 2)
            book.close()

    def test_ai_does_not_apply_plan(self):
        p = self.client.post("/api", json=self.data).json()
        with patch("src.server.analyze_project", side_effect=ValueError("Sai nguồn")):
            self.assertEqual(self.client.post("/api/1/ai", json={}).status_code, 400)
        self.assertEqual(len(self.client.get("/api/1/history").json()), 1)
        draft = dict(sequence=["CT02", "BT01"], model="test")
        with patch("src.server.analyze_project", return_value=draft):
            result = self.client.post("/api/1/ai", json={}).json()
        self.assertEqual(result["ai"], draft)
        for key in ("events", "finance", "schedule", "contract", "documents"):
            self.assertEqual(p[key], result[key])

    def test_permissions(self):
        password = secrets.token_hex()
        os.environ["OS_USERS"] = json.dumps({"A": ["viewer", password], "B": ["editor", password]})
        self.assertEqual(self.client.get("/api").status_code, 401)
        self.client.auth = ("A", password)
        self.assertEqual(self.client.get("/api").status_code, 200)
        self.assertEqual(self.client.post("/api", json=self.data).status_code, 403)
        self.client.auth = ("B", password)
        self.assertEqual(self.client.post("/api", json=self.data).json()["actor"], "B")
        self.assertEqual(self.client.post("/api", json=self.data,
                         headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)

    def test_scoped_access(self):
        for _ in range(2):
            self.client.post("/api", json=self.data)
        password = secrets.token_hex()
        os.environ["OS_USERS"] = json.dumps({"A": ["editor", password, [2]]})
        self.client.auth = ("A", password)
        self.assertEqual([p["id"] for p in self.client.get("/api").json()], [2])
        self.assertEqual(self.client.post("/api", json=self.data).status_code, 403)
        for suffix in ("", "/zip", "/history", "/preview"):
            self.assertEqual(self.client.get("/api/01" + suffix).status_code, 404)
            self.assertEqual(self.client.get("/api/2" + suffix).status_code, 200)
        for suffix in ("", "/plan"):
            self.assertEqual(self.client.post("/api/1" + suffix, json={}).status_code, 404)
        event = dict(kind="execution", code="BT01", period="2026-03-01", ref="NK",
                     zone="A", quantity="1", personnel="4", weather="Mưa", equipment="Máy trộn")
        self.assertEqual(self.client.post("/api/2", json=event).json()["events"][0]["weather"], "Mưa")

    def test_custom_forms_keep_requests_after_reschedule(self):
        self.client.post("/api", json=self.data)
        for ref in ("YC1", "YC2"):
            event = dict(kind="request", code="BT01", period="2026-03-01",
                         zone="A", ref=ref, quantity="1")
            self.assertEqual(self.client.post("/api/1", json=event).status_code, 200)
        titles = dict(request="Phiếu kiểm tra", minutes="Biên bản thử nghiệm")
        self.client.post("/api/1/templates", json=titles).raise_for_status()
        plan = dict(start="2026-03-01", sequence=["CT02", "BT01"], durations={"BT01": 1, "CT02": 2})
        forms = self.client.post("/api/1/plan", json=plan).json()["documents"]
        self.assertEqual(len(forms), 6)
        self.assertEqual(forms[-1]["request_ref"], "YC2")
        self.assertIsNone(forms[-1]["accepted_quantity"])
        pdf = PdfReader(BytesIO(self.client.get("/api/1/preview").content))
        self.assertIn(titles["minutes"], pdf.pages[-1].extract_text())
        self.assertIn("YC2", pdf.pages[-1].extract_text())
        self.assertNotEqual(self.client.get("/api/1/history").json()[0]["documents"][0]["title"],
                            titles["request"])

    def test_invalid(self):
        for bad in (dict(file="AAAA"), dict(contract=" "), dict(days=-1)):
            self.assertIn(self.client.post("/api", json=self.data | bad).status_code, (400, 422))
        self.assertEqual(self.client.get("/api").json(), [])

    def test_pilot(self):
        for name in ("Dự án 1", "Dự án 2"):
            p = self.client.post("/api", json=self.data | dict(name=name)).json()
            self.assertIsNone(p["diary"][0]["actual_quantity"])
        plan = dict(start="2026-02-01", sequence=["CT02", "BT01"], durations={"BT01": 1, "CT02": 2})
        p = self.client.post("/api/1/plan", json=plan).json()
        self.assertEqual(p["schedule"][1]["planned_start"], "2026-02-03")

        def post(kind, qty="", ref="A", period="1", status=200, confirmed=True):
            event = dict(kind=kind, quantity=qty, code="BT01", ref=ref, zone="Z",
                         period=period, confirmed=confirmed)
            response = self.client.post("/api/1", json=event)
            self.assertEqual(response.status_code, status, response.text)
            return response.json()

        post("execution", "5", period="2026-02-04")
        for kind in ("material", "test", "request"):
            post(kind)
        post("acceptance", "3", confirmed=False, status=400)
        post("acceptance", "3")
        post("asbuilt")
        post("asbuilt", period="2")
        post("payment", "1", status=400)
        post("eligibility", "4", status=400)
        post("eligibility", "2.5")
        post("payment", "1")
        post("payment", "1", period="2", status=400)
        post("payment", "2", "B", "2", 400)
        p = post("payment", "1.5", "B", "2")
        self.assertEqual(p["finance"][0]["amount"], "2500000.0")
        self.assertEqual(len(p["quality"][0]["versions"]), 2)
        self.assertEqual(self.client.get("/api/2").json()["events"], [])
        self.assertEqual(len(self.client.get("/api/1/history").json()), 2 + len(p["events"]))
        with ZipFile(BytesIO(self.client.get("/api/1/zip").content)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(json.loads(archive.read("project.json")), p)
            pdf = PdfReader(BytesIO(archive.read("du-thao.pdf")))
            self.assertIn("Cốt thép móng", pdf.pages[0].extract_text())
            word = Document(BytesIO(archive.read("du-thao.docx")))
            self.assertTrue(any("Cốt thép móng" in para.text for para in word.paragraphs))
            book = load_workbook(BytesIO(archive.read("du-thao.xlsx")))
            self.assertIn("2500000.0", [cell.value for cell in book["finance"][2]])
            book.close()
