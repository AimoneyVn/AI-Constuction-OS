from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from src.server import app
from src.modules.single_form import HEADERS, workbook_bytes


class SingleFormTests(TestCase):
    def test_one_print_sheet(self):
        temp = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, OS_DB=str(Path(temp)/"pilot.db"), OS_USERS="{}"))
        client = self.enterContext(TestClient(app))
        project = client.post("/api/demo", json={}).raise_for_status().json()
        path = "/api/1/form.xlsx"
        raw = client.get(path).raise_for_status().content
        book = load_workbook(BytesIO(raw))
        self.assertEqual(book.sheetnames, ["In", "DuLieu"])
        self.assertEqual(tuple(next(book["DuLieu"].values)), HEADERS)
        self.assertEqual(book["DuLieu"].max_row, 3)
        self.assertEqual(book["In"].data_validations.count, 2)
        for cell in ("B4", "E4"):
            self.assertFalse(book["In"][cell].protection.locked)
        self.assertIn("INDEX", book["In"]["B14"].value)
        self.assertEqual(load_workbook(BytesIO(raw), data_only=True)["In"]["B14"].value, project["register"][0]["work"])
        project["register"][0]["work"] = "=1+1"
        check = load_workbook(BytesIO(workbook_bytes(project)))
        self.assertEqual(check["DuLieu"]["B2"].data_type, "s")
        self.assertEqual(client.get("/mail-template.docx").status_code, 200)
        os.environ["OS_USERS"] = '{"reader":["viewer","demo",[2]]}'
        client.auth = ("reader", "demo")
        self.assertEqual(client.get(path).status_code, 404)
