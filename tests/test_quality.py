import json
import unittest

from src.modules.quality import review


def record(kind, **overrides):
    return dict({"code": "A", "zone": "Z", "ref": "D1", "kind": kind}, **overrides)


class QualityTests(unittest.TestCase):
    def test_missing_is_local_and_advisory(self):
        a, b, c = review([record("execution", notes="Mưa"), record("material"),
                          record("test", zone="Y"), record("test", code="B"),
                          record("payment")])
        self.assertEqual(a["records"][0]["notes"], "Mưa")
        self.assertIn("Kết quả thí nghiệm", a["missing"])
        for other in (b, c):
            self.assertNotIn("Kết quả thí nghiệm", other["missing"])
            self.assertIn("Hồ sơ vật liệu", other["missing"])

    def test_partial_requests_never_imply_acceptance(self):
        result = review([record("request", quantity="0.1"),
                         record("request", ref="D2"), record("acceptance")])
        drafts = json.loads(json.dumps(result))[0]["drafts"]
        self.assertEqual([d["request"] for d in drafts], ["D1", "D2"])
        self.assertEqual(drafts[0]["requested_quantity"], "0.1")
        self.assertIsNone(drafts[0]["accepted_quantity"])
        self.assertIsNone(drafts[1]["conclusion"])

    def test_version_history(self):
        first = record("asbuilt", period="R9", notes="v9")
        second = record("asbuilt", period="R10")
        versions = review([first, second])[0]["versions"]
        first["notes"] = "edited"
        self.assertEqual(versions[0]["notes"], "v9")
        self.assertEqual(versions[1]["period"], "R10")
        with self.assertRaises(ValueError):
            review([first, second, dict(first, period=" R9 ")])

    def test_invalid(self):
        for item in (record("asbuilt"), record("test", ref=" "),
                     record("execution", zone=None), record("unknown"), None):
            with self.subTest(item=item), self.assertRaises(ValueError):
                review([item])
