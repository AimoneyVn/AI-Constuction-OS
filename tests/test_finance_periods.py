import unittest

from src.modules.final_account import summarize
from src.modules.settlement import settlement


class PeriodTests(unittest.TestCase):
    rows = [dict(code="A", price="25", quantity="10")]

    def entry(self, kind, qty, ref, zone="X", **kwargs):
        return dict(kind=kind, code="A", zone=zone, quantity=str(qty), ref=ref, **kwargs)

    def test_three_periods(self):
        change = self.entry("variation", 2, "V", confirmed=True)
        events = [change]
        for zone in "XY":
            for kind in ("execution", "acceptance", "eligibility"):
                events.append(self.entry(kind, 6, kind, zone))
        for period, zone, qty in (("1", "X", 4), ("2", "Y", 5), ("3", "X", 2)):
            events.append(self.entry("payment", qty, "P"+period, zone, period=period))
        adjustments = [dict(kind="adjustment", category=k, amount=str(n), period=p,
                            confirmed=True, ref=k)
                       for k, n, p in (("advance", 50, "1"), ("recovery", -30, "2"),
                                       ("retention", -10, "3"), ("deduction", -5, "3"))]
        result = settlement(summarize(self.rows, events), adjustments)
        self.assertEqual(result["balance"], str(12*25 + 50 - 30 - 10 - 5 - 11*25))
        self.assertEqual([p["allocated"] for p in result["periods"]], ["100", "125", "50"])
        for event in (dict(change, confirmed=False, ref="V2"),
                      self.entry("payment", 1, "p2", "Y", period="4"),
                      self.entry("payment", 1, "P4", "X", period="4")):
            with self.subTest(event=event), self.assertRaises(ValueError):
                summarize(self.rows, events+[event])
        for i, amount in ((1, "-51"), (1, "1"), (3, "1")):
            modified = adjustments.copy()
            modified[i] = dict(modified[i], amount=amount)
            with self.assertRaises(ValueError):
                settlement([], modified)

    def test_zero_price_units_and_corrupt_balances(self):
        row = summarize([dict(self.rows[0], price="0")], [])[0]
        for changes in (dict(periods={"1": "1"}), dict(final_amount="1"), dict(remaining="1")):
            with self.assertRaises(ValueError):
                settlement([dict(row, **changes)], [])
        with self.assertRaises(ValueError):
            settlement([row, row], [])
