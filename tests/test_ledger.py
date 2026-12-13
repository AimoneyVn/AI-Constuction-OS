import unittest
from src.ledger import Ledger

class LedgerTests(unittest.TestCase):
    def test_partial(self):
        l=Ledger(); l.record('e','executed',100); l.record('a','accepted',70); l.record('p','allocated',30); l.record('q','allocated',40)
        self.assertEqual(l.allocated,70)
        with self.assertRaises(ValueError): l.record('r','allocated',1)
    def test_duplicate(self):
        l=Ledger(); l.record('e','executed',10)
        with self.assertRaises(ValueError): l.record('e','executed',10)
    def test_overaccept(self):
        with self.assertRaises(ValueError): Ledger().record('a','accepted',1)
