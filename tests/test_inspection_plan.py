import unittest
from src.modules.inspection_plan import build_register

class InspectionPlanTests(unittest.TestCase):
    def test_order_and_draft(self):
        rows = [dict(code=c, description=c, unit="m2", quantity=1, unit_price=2) for c in ["A","B"]]
        result = build_register(rows, "DEMO", ["B","A"])
        self.assertEqual([r["boq_code"] for r in result], ["B","A"])
        self.assertIsNone(result[0]["accepted_quantity"])
        for order in [["A"], ["A","A"], ["A","C"]]:
            with self.assertRaises(ValueError):
                build_register(rows, "DEMO", order)
