import base64
import json
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.backup import copy_verified
from src.server import app


class Alpha(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "alpha.db"
        self.enterContext(patch.dict(os.environ, OS_DB=str(self.db), OS_USERS="{}"))
        self.client = self.enterContext(TestClient(app))
        raw = self.client.get("/demo.xlsx").content
        self.data = dict(file=base64.b64encode(raw).decode(), name="Mẫu",
                         contract="DEMO", days=2, start="2026-01-01")

    def test_demo_backup(self):
        headers = {"Idempotency-Key": "fixture"}
        sample = self.client.post("/api/demo", json={}, headers=headers).raise_for_status().json()
        self.assertTrue(sample["demo"])
        self.assertEqual(sample["settlement"]["balance"], "650000.0")
        self.assertEqual(self.client.post("/api/demo", json={}, headers=headers).json(), sample)
        restored = self.db.with_name("restored.db")
        copy_verified(self.db, restored)
        with patch.dict(os.environ, OS_DB=str(restored)):
            self.assertEqual(self.client.get("/api/1").json(), sample)
            self.client.get("/api/1/zip").raise_for_status()

    def test_repeat_import_and_edit(self):
        headers = {"Idempotency-Key": "retry"}
        p = self.client.post("/api", json=self.data, headers=headers).raise_for_status().json()
        literal = "DEMO ' ; -- Đá"
        profile = dict(name=literal, building="Nhà A", contractor="DEMO", package="Gói", section="Thô")
        self.client.post("/api/1/profile", json=profile).raise_for_status()
        retry = self.client.post("/api", json=self.data, headers=headers).json()
        self.assertEqual(retry["documents"][0]["project_name"], literal)
        self.assertEqual(self.client.get("/api/1/history").json()[0], p)
        self.assertEqual(len(self.client.get("/api").json()), 1)
        conflict = self.client.post("/api", json=self.data | {"name":"Khác"}, headers=headers)
        self.assertEqual(conflict.status_code, 400)

    def test_hidden_work_and_scope(self):
        self.client.post("/api", json=self.data).raise_for_status()
        scope = dict(code="BT01", zone="A")
        check = scope | dict(required=["material", "acceptance"])
        self.client.post("/api/1/checklist", json=check).raise_for_status()
        self.client.post("/api/1", json=scope | dict(kind="material", ref="VL", zone="B")).raise_for_status()
        self.client.post("/api/1", json=scope | dict(kind="execution", ref="NK",
                         quantity="15", period="2026-01-02")).raise_for_status()
        item = scope | dict(kind="acceptance", quantity="15", ref="NT", confirmed=True, concealed=True)
        pdf = self.client.get("/api/1/preview").content
        attachment = dict(name="DEMO.pdf", content=base64.b64encode(pdf).decode())
        for fields in ({}, {"review_ref":"KT"}, {"attachment":attachment}):
            self.assertEqual(self.client.post("/api/1", json=item | fields).status_code, 400)
        item.update(attachment=attachment, review_ref="KT")
        p = self.client.post("/api/1", json=item).raise_for_status().json()
        self.assertEqual(p["checklists"][0]["missing"], ["material"])
        self.assertEqual(p["finance"][0]["accepted"], "15")
        eligible = scope | dict(kind="eligibility", quantity="13", ref="DK", confirmed=True)
        self.assertEqual(self.client.post("/api/1", json=eligible).status_code, 400)
        eligible["quantity"] = "10"
        self.client.post("/api/1", json=eligible).raise_for_status()
        reduction = scope | dict(kind="variation", quantity="-2", confirmed=True, ref="DC")
        self.client.post("/api/1", json=reduction).raise_for_status()
        self.assertEqual(self.client.post("/api/1", json=reduction | {"ref":"DC2"}).status_code, 400)
        self.assertEqual(len(self.client.get("/api/1/history").json()), 7)

    def test_historical_download(self):
        original = self.client.post("/api", json=self.data).json()
        self.client.post("/api", json=self.data).raise_for_status()
        self.client.post("/api/1/profile", json={"name":"Đổi tên"}).raise_for_status()
        latest, first = self.client.get("/api/1/revisions").json()
        self.assertEqual(latest["operation"], "profile")
        query = "/zip?revision=" + str(first["revision"])
        self.assertEqual(self.client.get("/api/2" + query).status_code, 404)
        with ZipFile(BytesIO(self.client.get("/api/1" + query).content)) as archive:
            self.assertEqual(json.loads(archive.read("project.json")), original)
        self.assertEqual(self.client.get("/api/1").json()["name"], "Đổi tên")

    def test_access_and_errors(self):
        self.client.post("/api", json=self.data).raise_for_status()
        os.environ["OS_USERS"] = "null"
        self.assertEqual(self.client.get("/session").status_code, 503)
        password = secrets.token_hex()
        os.environ["OS_USERS"] = json.dumps({"reader":["viewer",password,[1]]})
        self.client.auth = ("reader",password)
        self.assertFalse(self.client.get("/session").json()["can_edit"])
        for path in ("/api/demo", "/api/1/checklist", "/api/1/profile"):
            self.assertEqual(self.client.post(path, json={}).status_code, 403)
        os.environ["OS_USERS"] = "{}"
        invalid = self.client.post("/api", json=self.data | {"days":password})
        self.assertEqual(invalid.status_code, 422)
        self.assertNotIn(password, invalid.text)
