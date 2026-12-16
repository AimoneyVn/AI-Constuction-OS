"""Synthetic regression coverage for quality review presentation."""
from copy import deepcopy
import unittest

from src.modules.quality_review_view import quality_review_rows


class QualityReviewViewTests(unittest.TestCase):
    def test_mixed_diagnostics_preserve_traceability(self):
        doc = dict(document_id="DEMO-1", contract_ref="DEMO-C",
                   boq_code="DEMO-A", inspection_date="2026-01-01",
                   actual_quantity="2", accepted_quantity="3",
                   evidence_ref=None, reviewer="DEMO-R", status="draft")
        before = deepcopy(doc)
        common = dict(document_id="DEMO-1", contract_ref="DEMO-C",
                      boq_code="DEMO-A")
        self.assertEqual(quality_review_rows(iter([doc])), [
            dict(common, category="missing_quality", code="evidence_ref"),
            dict(common, category="invalid_quality", code="accepted_exceeds_actual"),
        ])
        self.assertEqual(doc, before)
        doc.update(evidence_ref="DEMO-E", accepted_quantity="1")
        self.assertEqual(quality_review_rows([doc]), [])
        self.assertEqual(doc["status"], "draft")

    def test_empty(self):
        self.assertEqual(quality_review_rows([]), [])
