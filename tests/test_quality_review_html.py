"""Synthetic regression for HTML quality diagnostics."""
import unittest
from copy import deepcopy
from src.modules.quality_review_html import render_quality_review


class QualityReviewHtmlTests(unittest.TestCase):
    def test_render_and_correct(self):
        doc = dict(document_id="<script>DEMO</script>", contract_ref="DEMO-C",
                   boq_code="DEMO-A", inspection_date="2026-01-01",
                   actual_quantity="2", accepted_quantity="3",
                   evidence_ref=None, reviewer="DEMO-R", status="draft")
        before = deepcopy(doc)
        page = render_quality_review(iter([doc]))
        self.assertIn("Số cảnh báo: 2", page)
        self.assertIn("Thiếu tham chiếu bằng chứng", page)
        self.assertIn("Khối lượng nghiệm thu vượt thực tế", page)
        self.assertIn("&lt;script&gt;DEMO&lt;/script&gt;", page)
        self.assertNotIn("<script>", page)
        self.assertEqual(doc, before)
        doc.update(evidence_ref="DEMO-E", accepted_quantity="1")
        self.assertIn("Số cảnh báo: 0", render_quality_review([doc]))
        self.assertEqual(doc["status"], "draft")
        self.assertIn("Số cảnh báo: 0", render_quality_review([]))
