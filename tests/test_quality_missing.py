"""Synthetic regression tests for read-only quality completeness checks."""
from copy import deepcopy
from datetime import date
from decimal import Decimal
import unittest

from src.modules.dossier_pipeline import build_dossier, review_quality
from src.modules.quality_missing import missing_quality_fields, REQUIRED_FIELDS


class QualityMissingTests(unittest.TestCase):
    def test_pipeline_drafts_report_all_missing_fields(self):
        rows = [dict(code="DEMO-A", description="Bê tông giả lập",
                     unit="m3", quantity=Decimal("2.5"),
                     unit_price=Decimal("100"))]
        dossier = build_dossier(rows, "DEMO-CONTRACT", ["DEMO-A"],
                                date(2026, 1, 1), {"DEMO-A": 1})
        docs = dossier["documents"]
        before = deepcopy(docs)
        issues = missing_quality_fields(docs)
        self.assertEqual(dossier["missing_quality"], issues)
        self.assertEqual(dossier["invalid_quality"], [])
        self.assertTrue(all(doc["status"] == "draft" for doc in docs))
        self.assertTrue(docs)
        self.assertEqual(len(issues), len(docs))
        for doc, issue in zip(docs, issues):
            self.assertEqual(issue["document_id"], doc["document_id"])
            self.assertEqual(issue["contract_ref"], "DEMO-CONTRACT")
            self.assertEqual(issue["boq_code"], "DEMO-A")
            self.assertEqual(issue["missing_fields"], REQUIRED_FIELDS)
        self.assertEqual(docs, before)

    def test_zero_is_present_and_blank_is_missing(self):
        doc = dict(document_id="DEMO-1", contract_ref="DEMO-CONTRACT",
                   boq_code="DEMO-A", inspection_date=date(2026, 1, 1),
                   actual_quantity=Decimal("0"), accepted_quantity=Decimal("0"),
                   evidence_ref="  ", reviewer=None, status="draft")
        self.assertEqual(missing_quality_fields([doc])[0]["missing_fields"],
                         ("evidence_ref", "reviewer"))
        doc.update(evidence_ref="DEMO-EVIDENCE", reviewer="DEMO-REVIEWER")
        self.assertEqual(missing_quality_fields([doc]), [])
        self.assertEqual(doc["status"], "draft")

    def test_empty_input(self):
        self.assertEqual(missing_quality_fields([]), [])

    def test_recheck_after_data_entry(self):
        doc = dict(document_id="DEMO-1", contract_ref="DEMO-CONTRACT",
                   boq_code="DEMO-A", status="draft")
        self.assertTrue(review_quality([doc])["missing_quality"])
        doc.update(inspection_date=date(2026, 1, 1),
                   actual_quantity=Decimal("2"), accepted_quantity=Decimal("3"),
                   evidence_ref="DEMO-EVIDENCE", reviewer="DEMO-REVIEWER")
        before = deepcopy(doc)
        report = review_quality(iter([doc]))
        self.assertEqual(report["missing_quality"], [])
        self.assertEqual(report["invalid_quality"][0]["errors"],
                         ("accepted_exceeds_actual",))
        self.assertEqual(doc, before)
        doc["accepted_quantity"] = Decimal("1")
        self.assertEqual(review_quality([doc]),
                         dict(missing_quality=[], invalid_quality=[]))
        self.assertEqual(doc["status"], "draft")
        self.assertEqual(review_quality([]),
                         dict(missing_quality=[], invalid_quality=[]))
