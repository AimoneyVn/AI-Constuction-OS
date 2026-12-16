"""Synthetic regression tests for Vietnamese quality presentation."""
import unittest
from copy import deepcopy

from src.modules.quality_review_vi import quality_message_vi, quality_review_rows_vi
from src.modules.quality_missing import REQUIRED_FIELDS


class QualityReviewViTests(unittest.TestCase):
    def test_known_codes_and_fallback(self):
        for code in (*REQUIRED_FIELDS, "actual_quantity_invalid",
                     "accepted_quantity_invalid", "accepted_exceeds_actual"):
            with self.subTest(code=code):
                self.assertNotIn("chưa có bản dịch", quality_message_vi(code))
        self.assertIn("future_code", quality_message_vi("future_code"))

    def test_mixed_diagnostics_and_correction(self):
        doc = dict(document_id="DEMO-1", contract_ref="DEMO-C",
                   boq_code="DEMO-A", inspection_date="2026-01-01",
                   actual_quantity="2", accepted_quantity="3",
                   evidence_ref=None, reviewer="DEMO-R", status="draft")
        before = deepcopy(doc)
        rows = quality_review_rows_vi(iter([doc]))
        self.assertEqual([r["code"] for r in rows],
                         ["evidence_ref", "accepted_exceeds_actual"])
        self.assertEqual([r["message"] for r in rows],
                         ["Thiếu tham chiếu bằng chứng",
                          "Khối lượng nghiệm thu vượt thực tế"])
        self.assertTrue(all(r["document_id"] == "DEMO-1" for r in rows))
        self.assertEqual(doc, before)
        doc.update(evidence_ref="DEMO-E", accepted_quantity="1")
        self.assertEqual(quality_review_rows_vi([doc]), [])
        self.assertEqual(doc["status"], "draft")
        self.assertEqual(quality_review_rows_vi([]), [])
