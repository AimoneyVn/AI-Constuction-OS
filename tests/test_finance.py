import unittest
from decimal import localcontext

from src.modules.final_account import summarize


def event(kind, quantity, ref="A", zone="Z", period="1"):
    return dict(kind=kind, quantity=quantity, ref=ref, zone=zone,
                period=period, code="X")


class FinanceTests(unittest.TestCase):
    rows = [dict(code="X", quantity="1", price="0.35")]
    history = [event("execution", "0.8"), event("acceptance", "0.4"),
               event("eligibility", "0.4"), event("payment", "0.1")]

    def test_partial_and_periods(self):
        events = self.history + [event("acceptance", "0.3", "B"),
                                 event("eligibility", "0.3", "B"),
                                 event("payment", "0.2", "B", period="2"),
                                 {"kind": "diary"}]
        with localcontext() as ctx:
            ctx.prec = 2
            account, = summarize(self.rows, events)
        self.assertEqual(account["amount"], "0.105")
        self.assertEqual(account["final_amount"], "0.245")
        self.assertEqual(account["remaining"], "0.4")
        self.assertEqual(account["periods"], {"1": "0.1", "2": "0.2"})

    def test_variations(self):
        events = self.history + [event("variation", "0.6"),
                                 event("variation", "-0.2", "B"),
                                 event("execution", "0.6", zone="Y")]
        account, = summarize(self.rows, events)
        self.assertEqual(account["executed"], "1.4")
        self.assertEqual(account["ceiling"], "1.4")

    def test_reject_overruns_duplicates_and_missing_source(self):
        for extra in [
            event("payment", "0.1", "a", period="2"),
            event("payment", "0.4", "B"), event("payment", "0.1", zone="Y"),
            event("payment", "0.1", "B", period=""),
            event("acceptance", "0.1", zone="Y"), event("variation", "-0.3"),
            event("execution", "0.3", zone="Y"), event("execution", "0.1", " "),
            dict(event("execution", "0.1"), code="Y"),
        ]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                summarize(self.rows, self.history + [extra])

    def test_invalid_numbers_and_duplicate_codes(self):
        for qty in ["NaN", "1e30", "-1", "0", "Infinity", "1,2", 0.5, None]:
            with self.subTest(qty=qty), self.assertRaises(ValueError):
                summarize(self.rows, [event("execution", qty)])
        with self.assertRaises(ValueError):
            summarize(self.rows * 2, [])
