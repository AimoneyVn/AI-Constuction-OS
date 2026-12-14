import unittest

from src.modules.proposals import propose


class ProposalTests(unittest.TestCase):
    def test_review_only(self):
        rows = [dict(code="B", description="Trát tường tầng 1"),
                dict(code="C", description="Kiểm tra"),
                dict(code="A", description="XÂY   TƯỜNG gạch")]
        result = propose(rows)
        self.assertEqual([r["code"] for r in result], ["B", "C", "A"])
        self.assertEqual(result[0]["predecessor"], "A")
        self.assertIn("trát tường", result[0]["reason"])
        self.assertEqual(result[1]["category"], "Chưa phân loại")
        self.assertNotIn("predecessor", rows[0])

    def test_scope_and_ambiguity(self):
        rows = [dict(code="A", description="Đào đất", location="L1"),
                dict(code="B", description="Bê tông lót", location="L2")]
        self.assertIsNone(propose(rows)[1]["predecessor"])
        rows.append(dict(code="C", description="Đào đất", location="L2"))
        self.assertEqual(propose(rows)[1]["predecessor"], "C")
        rows.append(dict(code="D", description="Đào móng", location="L2"))
        self.assertIsNone(propose(rows)[1]["predecessor"])
        with self.assertRaises(ValueError):
            propose(rows + rows)

    def test_multiple_categories(self):
        proposal, = propose([dict(code="A", description="Xây tường và trát tường")])
        self.assertEqual(proposal["category"], "Chưa phân loại")
        self.assertIsNone(proposal["predecessor"])
