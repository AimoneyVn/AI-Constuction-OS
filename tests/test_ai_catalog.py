import json
import os
import unittest
from unittest.mock import patch

import httpx

from src.modules.ai_catalog import propose_catalog


def row(i, description, zone="A", sheet="BOQ", unit="kg"):
    return {
        "id": i,
        "code": f"M{i}",
        "description": description,
        "zone": zone,
        "sheet": sheet,
        "unit": unit,
    }


@patch.dict(os.environ, {}, clear=True)
class CatalogTests(unittest.TestCase):
    def test_sequence_split_and_merge(self):
        rows = [
            row(1, "Đổ bê tông dầm"),
            row(2, "Gia công cốt thép dầm"),
            row(3, "Cung cấp và lắp đặt ống PVC"),
            row(4, "LẮP DỰNG cốt thép dầm"),
        ]
        entries = propose_catalog(rows, False)
        self.assertEqual([e["sources"] for e in entries], [[3], [3], [2, 4], [1]])
        self.assertEqual([e["kind"] for e in entries], ["NTVL", "NTCV", "NTCV", "NTCV"])
        self.assertEqual([e["order"] for e in entries], [1, 2, 3, 4])
        self.assertIn("che khuất", entries[2]["reason"])
        self.assertIn("PVC", entries[0]["title"])
        self.assertTrue(all("quantity" not in e for e in entries))

    def test_ambiguous_scope(self):
        for change in ({"zone": "B"}, {"sheet": "Khác"}, {"unit": "tấn"}):
            entries = propose_catalog(
                [
                    row(1, "Gia công cốt thép dầm"),
                    row(2, "Lắp dựng cốt thép dầm", **change),
                ],
                False,
            )
            self.assertEqual(len(entries), 2)
        with self.assertRaises(ValueError):
            propose_catalog([row(1, "A"), row(1, "B")], False)

    @patch("src.modules.ai_catalog.httpx.post")
    def test_model(self, post):
        rows = [row(8, "Trần thạch cao"), row(3, "Rào tạm")]
        fallback = propose_catalog(rows, False)
        post.assert_not_called()
        items = [{"id": 8, "stage": "Hoàn thiện"}, {"id": 3, "stage": "Chuẩn bị"}]
        for data in [
            items[:1],
            items * 2,
            [items[0], {"id": 99, "stage": "Chuẩn bị"}],
            [items[0], dict(items[1], approved=True)],
            items,
        ]:
            post.return_value = httpx.Response(
                200,
                request=httpx.Request("POST", "http://127.0.0.1"),
                json={"done": True, "response": json.dumps({"items": data})},
            )
            catalog = propose_catalog(rows)
            if data == items:
                self.assertEqual(catalog[0]["sources"], [3])
                self.assertIn("Ollama", catalog[0]["engine"])
            else:
                self.assertEqual(catalog, fallback)
        post.side_effect = httpx.ReadTimeout("timeout")
        self.assertEqual(propose_catalog(rows), fallback)
        post.reset_mock()
        os.environ["OS_OLLAMA_URL"] = "http://example.com"
        self.assertEqual(propose_catalog(rows), fallback)
        post.assert_not_called()

    def test_frame_and_supply(self):
        result = propose_catalog(
            [
                row(1, "Ván khuôn, cốt thép và đổ bê tông dầm"),
                row(2, "Cung cấp, lắp đặt ống PVC"),
            ],
            False,
        )
        self.assertEqual(len(result), 5)
        self.assertEqual(result[0]["kind"], "NTVL")
        self.assertEqual(
            [r["title"] for r in result if r["sources"] == [1]],
            ["Ván khuôn dầm", "Cốt thép dầm", "Đổ bê tông dầm"],
        )

    @patch("src.modules.ai_catalog.httpx.post")
    def test_semantic_grouping(self, post):
        rows = [
            row(1, "Chế tạo khung cửa"),
            row(2, "Lắp ráp khung cửa"),
            row(3, "Sơn lót và sơn phủ"),
        ]
        items = [
            {"id": 1, "stage": "Lắp đặt", "partner": 2},
            {"id": 2, "stage": "Lắp đặt"},
            {
                "id": 3,
                "stage": "Hoàn thiện",
                "parts": [
                    {"fragment": "Sơn lót", "stage": "Hoàn thiện"},
                    {"fragment": "sơn phủ", "stage": "Hoàn thiện"},
                ],
            },
        ]

        def run():
            post.return_value = httpx.Response(
                200,
                request=httpx.Request("POST", "http://127.0.0.1"),
                json={"done": True, "response": json.dumps({"items": items})},
            )
            return propose_catalog(rows)

        result = run()
        self.assertEqual([r["sources"] for r in result], [[1, 2], [3], [3]])
        self.assertEqual(result[-1]["title"], "sơn phủ")
        for change in [
            {"zone": "B"},
            {"unit": "m"},
            {"sheet": "other"},
            {"description": "Lắp ráp khung sắt"},
        ]:
            with patch.dict(rows[1], change):
                self.assertEqual(run(), propose_catalog(rows, False))
        for partner in [1, 99]:
            with patch.dict(items[0], {"partner": partner}):
                self.assertEqual(run(), propose_catalog(rows, False))
        items[2]["parts"][0]["fragment"] = "Sơn lót 15kg"
        self.assertEqual(run(), propose_catalog(rows, False))
