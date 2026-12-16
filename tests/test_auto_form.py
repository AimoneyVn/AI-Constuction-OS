import os
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfReader
from src.server import app


class AutoForms(TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, OS_DB=tmp+"/test.db", OS_USERS="{}"))
        self.client = self.enterContext(TestClient(app))
        self.p = self.client.post("/api/demo", json={}).raise_for_status().json()

    def test_each_request(self):
        docs = [d for d in self.p["documents"] if d.get("request_ref")]
        self.assertEqual(len(docs), 2)
        for doc in docs:
            for kind in ("minutes", "request"):
                args = dict(code=doc["boq_code"], source=doc["document_id"])
                url = "/api/1/draft/"+kind
                pdf = PdfReader(BytesIO(self.client.get(url+".pdf", params=args).raise_for_status().content))
                word = Document(BytesIO(self.client.get(url+".docx", params=args).raise_for_status().content))
                self.assertEqual(len(pdf.pages), 1)
                for text in (pdf.pages[0].extract_text(), " ".join(p.text for p in word.paragraphs)):
                    for key in ("request_ref", "zone", "request_period", "requested_quantity"):
                        self.assertIn(doc[key], text)
                    self.assertIn("Chưa xác nhận", text)
                    self.assertNotIn(next(d["request_ref"] for d in docs if d!=doc), text)
                self.assertEqual(self.client.get(url+".pdf", params=args | {"code":"DEMO-02"}).status_code, 400)
        self.assertEqual(self.client.get("/api/1").json(), self.p)

    def test_off_plan_and_access(self):
        url = "/api/1/draft/diary.pdf"
        args = dict(code="DEMO-02", source="2027-01-01")
        self.assertEqual(self.client.get(url, params=args).status_code, 400)
        self.client.post("/api/1", json=dict(code="DEMO-02", kind="execution", quantity="1.5",
                         ref="NK-X", zone="DEMO X", period=args["source"])).raise_for_status()
        self.assertEqual(self.client.get(url, params=args | {"version": self.p["recorded"]}).status_code, 409)
        pdf = PdfReader(BytesIO(self.client.get(url, params=args).raise_for_status().content))
        self.assertIn("NK-X", pdf.pages[0].extract_text())
        self.assertIn("NGOÀI KẾ HOẠCH", pdf.pages[0].extract_text())
        os.environ["OS_USERS"] = '{"reader":["viewer","demo",[2]]}'
        self.client.auth = ("reader", "demo")
        self.assertEqual(self.client.get(url, params=args).status_code, 404)

    def test_batch_request_pairs(self):
        from zipfile import ZipFile
        import json
        docs = [d for d in self.p["documents"] if d.get("request_ref")]
        url = "/api/1/batch.zip"
        args = dict(mode="requests", indices="0,1", version=self.p["recorded"])
        for change, status in ((dict(mode="other"), 400), (dict(indices="2"), 400),
                               (dict(indices="0,0"), 400), (dict(version="old"), 409)):
            self.assertEqual(self.client.get(url, params=args | change).status_code, status)
        with ZipFile(BytesIO(self.client.get(url, params=args).raise_for_status().content)) as z:
            manifest = json.loads(z.read("Doi-chieu.json"))
            self.assertEqual([r["zone"] for r in manifest["requests"]], ["DEMO A", "DEMO B"])
            pdf = PdfReader(BytesIO(z.read("Du-thao-theo-phieu.pdf")))
            self.assertEqual(len(pdf.pages), 4)
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                self.assertIn(docs[i//2]["request_ref"], text)
                self.assertNotIn(docs[1-i//2]["request_ref"], text)
                self.assertIn("Chưa xác nhận", text)
        self.assertEqual(self.client.get("/api/1").json(), self.p)
