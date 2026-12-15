"""Synthetic Phase 1 regression: Excel input to linked quality drafts."""
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import Workbook
from src.modules.boq_import import read_xlsx
from src.modules.dossier_pipeline import build_dossier


class ExcelDossierIntegrationTests(unittest.TestCase):
    def test_excel_to_quality_drafts(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.xlsx"
            book = Workbook()
            book.active.append(["code", "description", "unit", "quantity", "unit_price"])
            book.active.append(["DEMO-A", "Bê tông giả lập", "m3", 2.5, 100])
            book.active.append(["DEMO-B", "Ván khuôn giả lập", "m2", 4, 0])
            book.save(path)
            book.close()
            rows = read_xlsx(path)
        dossier = build_dossier(rows, "DEMO-CONTRACT", ["DEMO-B", "DEMO-A"],
                                date(2026, 1, 1), {"DEMO-A": 2, "DEMO-B": 1})
        self.assertEqual([r["boq_code"] for r in dossier["register"]],
                         ["DEMO-B", "DEMO-A"])
        self.assertEqual(len(dossier["diary"]), 3)
        self.assertEqual(len(dossier["documents"]), 4)
        for doc in dossier["documents"]:
            self.assertEqual(doc["contract_ref"], "DEMO-CONTRACT")
            self.assertEqual(doc["status"], "draft")
            self.assertIsNone(doc["accepted_quantity"])
            self.assertIsNone(doc["evidence_ref"])
            self.assertIsNone(doc["reviewer"])
            if doc["boq_code"] == "DEMO-A":
                self.assertEqual(doc["planned_quantity"], Decimal("2.5"))
                self.assertEqual(doc["work"], "Bê tông giả lập")
        for entry in dossier["diary"]:
            self.assertIsNone(entry["actual_quantity"])
            self.assertIsNone(entry["evidence_ref"])
