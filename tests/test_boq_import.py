import unittest
from decimal import Decimal
from src.modules.boq_import import validate_rows

class BOQTests(unittest.TestCase):
    def test_valid(self):
        row = dict(code="DEMO", description="Synthetic", unit="m2", quantity="1.25", unit_price="10")
        self.assertEqual(validate_rows([row])[0]["quantity"], Decimal("1.25"))
        with self.assertRaises(ValueError):
            validate_rows([row, row])
        for value in ["NaN", "Infinity", "-1", "0"]:
            with self.assertRaises(ValueError):
                validate_rows([dict(row, quantity=value)])
    def test_empty(self):
        with self.assertRaises(ValueError):
            validate_rows([])
