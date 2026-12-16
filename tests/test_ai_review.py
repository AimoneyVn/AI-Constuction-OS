import json
import os
import unittest
from unittest.mock import patch

import httpx

from src.modules.ai_review import analyze_project


@patch.dict(os.environ, {}, clear=True)
@patch("src.modules.ai_review.httpx.post")
class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.project = dict(contract="Hợp đồng\n\n Nghiệm thu", events=["private"],
                            rows=[dict(code="A", description="Xây"),
                                  dict(code="B", description="Sơn")])
        self.result = dict(sequence=["A", "B"],
                           clauses=[dict(line=3, quote=" Nghiệm thu", topic="Nghiệm thu")],
                           proposals=[dict(code=c, predecessor=p, category="Tường", reason="Thứ tự")
                                      for c, p in [("A", None), ("B", "A")]])

    def run_model(self, post):
        post.return_value = httpx.Response(
            200, request=httpx.Request("POST", "http://127.0.0.1"),
            json={"done": True, "response": json.dumps(self.result)})
        return analyze_project(self.project)

    def test_local(self, post):
        self.assertEqual(self.run_model(post), dict(self.result, model="qwen2.5:1.5b"))
        self.assertEqual(str(post.call_args.args[0]), "http://127.0.0.1:11434/api/generate")
        self.assertNotIn("private", post.call_args.kwargs["json"]["prompt"])
        self.assertFalse(post.call_args.kwargs["trust_env"])

    def test_remote(self, post):
        os.environ["OS_OLLAMA_URL"] = "http://localhost@example.com"
        with self.assertRaises(ValueError):
            analyze_project(self.project)
        post.assert_not_called()

    def test_unavailable(self, post):
        post.side_effect = httpx.ReadTimeout("timeout")
        with self.assertRaises(ValueError):
            analyze_project(self.project)

    def test_invalid(self, post):
        for target, changes in [
            (self.result["clauses"][0], dict(line=True)),
            (self.result["clauses"][0], dict(quote="Nghiệm thu")),
            (self.result["clauses"][0], dict(line=4)),
            (self.result, dict(approved=True)),
            (self.result, dict(sequence=["A", "A"])),
            (self.result, dict(sequence=["B", "A"])),
            (self.result["proposals"][0], dict(code="B")),
            (self.result["proposals"][0], dict(predecessor="B")),
            (self.result["proposals"][0], dict(predecessor="C")),
        ]:
            with self.subTest(changes=changes), patch.dict(target, changes):
                with self.assertRaises(ValueError):
                    self.run_model(post)
