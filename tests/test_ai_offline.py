import unittest
from copy import deepcopy
from unittest.mock import patch

import httpx

from src.modules.ai_review import analyze_project


class OfflineReview(unittest.TestCase):
    @patch("src.modules.ai_review.httpx.post", side_effect=httpx.ConnectError("offline"))
    def test_review_when_disconnected(self, _):
        project = dict(contract="Hợp đồng\n Nghiệm thu theo đợt", rows=[
            dict(code="B", description="Đổ bê tông móng"),
            dict(code="A", description="Gia công cốt thép móng", source_sheet="DT", source_row=8),
            *[dict(code=str(i), description="Chưa rõ") for i in range(98)]])
        original = deepcopy(project)
        review = analyze_project(project)
        self.assertEqual(project, original)
        self.assertIn("ngoại tuyến", review["model"])
        self.assertEqual(review["clauses"][0]["line"], 2)
        self.assertEqual(review["clauses"][0]["quote"], " Nghiệm thu theo đợt")
        self.assertLess(review["sequence"].index("A"), review["sequence"].index("B"))
        self.assertEqual(len(review["proposals"]), 100)
        reason = review["proposals"][1]["reason"]
        self.assertIn("DT, dòng 8", reason)
        self.assertIn("che khuất", reason)
        self.assertIn("Chưa phân loại", review["proposals"][2]["category"])
