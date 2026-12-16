"""Synthetic regression tests for quality quantity validation."""
from copy import deepcopy
from decimal import Decimal
import unittest

from src.modules.quality_validation import invalid_quality_quantities


class QualityValidationTests(unittest.TestCase):
    def doc(self, actual, accepted):
        return dict(document_id="DEMO-1", contract_ref="DEMO-C",
                    boq_code="DEMO-A", actual_quantity=actual,
                    accepted_quantity=accepted, status="draft")

    def test_invalid_values(self):
        for value in (-1, "NaN", "Infinity", True, "bad", []):
            with self.subTest(value=value):
                doc = self.doc(value, value)
                before = deepcopy(doc)
                self.assertEqual(invalid_quality_quantities([doc])[0]["errors"],
                                 ("actual_quantity_invalid", "accepted_quantity_invalid"))
                self.assertEqual(doc, before)

    def test_overacceptance(self):
        doc = self.doc(Decimal("1.25"), "1.26")
        self.assertEqual(invalid_quality_quantities([doc]),
                         [dict(document_id="DEMO-1", contract_ref="DEMO-C",
                               boq_code="DEMO-A", errors=("accepted_exceeds_actual",))])

    def test_valid_partial_zero_and_missing(self):
        docs = [self.doc("2.5", "1.2"), self.doc(0, 0),
                self.doc(None, " "), self.doc("2", None)]
        before = deepcopy(docs)
        self.assertEqual(invalid_quality_quantities(docs), [])
        self.assertEqual(docs, before)
        self.assertEqual(invalid_quality_quantities([]), [])
