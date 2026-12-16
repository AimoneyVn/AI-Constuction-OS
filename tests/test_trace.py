import unittest
from src.modules.trace import link


class TraceTests(unittest.TestCase):
    def test_split_by_source(self):
        request = dict(kind="request", ref="YC", period="1", code="X", zone="A", quantity="0.3")
        acceptance = dict(request, kind="acceptance", source_index=1, quantity="0.1", ref="NT1")
        events = [request]
        link(events, acceptance)
        self.assertEqual(acceptance["source_ref"], "YC")
        events.append(acceptance)
        link(events, dict(acceptance, quantity="0.2"))
        for bad in (dict(quantity="0.200000000000000001"), dict(zone="B"),
                    dict(code="Y"), dict(source_index=0), dict(source_index=3),
                    dict(source_index=2), dict(kind="payment")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                link(events, acceptance | bad)
