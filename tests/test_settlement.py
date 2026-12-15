import json
import unittest
from decimal import localcontext

from src.modules.final_account import summarize
from src.modules.settlement import settlement


def adjustment(**kwargs):
    return dict({"kind": "adjustment", "ref": "T1", "category": "tax",
                 "amount": "+0.03", "confirmed": True, "period": "1"}, **kwargs)


class SettlementTests(unittest.TestCase):
    def test_multiple_codes_and_periods(self):
        rows = [dict(code=c, quantity="3", price="0.12") for c in "AB"]
        events = [dict(kind=k, code=c, zone="X", quantity="3", ref="D")
                  for c in "AB" for k in ("execution", "acceptance", "eligibility")]
        events.extend(dict(kind="payment", code=c, zone="X", quantity="1", period=p, ref=p)
                      for c in "AB" for p in "12")
        events.extend([adjustment(), adjustment(ref="R", category="retention",
                                                amount="-0.05", period="3")])
        result = settlement(summarize(rows, events), events)
        json.dumps(result)
        self.assertEqual(result["gross"], "0.72")
        self.assertEqual(result["allocated"], "0.48")
        self.assertEqual(result["net"], "0.70")
        self.assertEqual(result["balance"], "0.22")
        self.assertEqual(result["periods"][0], dict(period="1", allocated="0.24",
                                                    adjustments="0.03", refs=["T1"]))
        self.assertEqual(result["periods"][2]["allocated"], "0")

    def test_precision(self):
        with localcontext() as ctx:
            ctx.prec = 3
            target = "123456789123456789123456789.000000000001"
            self.assertEqual(settlement([], [adjustment(amount=target)])["net"], target)

    def test_invalid(self):
        for changes in (dict(confirmed=1), dict(confirmed=False), dict(period=" "),
                        dict(category="bad"), dict(ref=""), *(
                            dict(amount=v) for v in ("NaN", "Inf", "1e3", "1,2", 0.1, None))):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                settlement([], [adjustment(**changes)])
        with self.assertRaises(ValueError):
            settlement([], [adjustment(), adjustment(ref=" t1 ", period="2")])
        with self.assertRaises(ValueError):
            settlement([dict(amount="2", price="2", final_amount="3", periods={})], [])
