import unittest
from datetime import date
from src.modules.dossier_pipeline import build_dossier

class DossierPipelineTests(unittest.TestCase):
    def test_linked_drafts(self):
        rows = [dict(code=c, description=c, unit="m2", quantity=2, unit_price=3)
                for c in ("A", "B")]
        result = build_dossier(rows, "DEMO", ["B", "A"], date(2026,1,1), {"A":1,"B":2})
        self.assertEqual(len(result["diary"]), 3)
        docs = result["documents"]
        self.assertEqual(len(docs), 4)
        self.assertEqual(len({d["document_id"] for d in docs}), 4)
        self.assertEqual([d["boq_code"] for d in docs], ["B","B","A","A"])
        self.assertEqual(docs[-1]["planned_start"], date(2026,1,3))
        for doc in docs:
            self.assertEqual(doc["contract_ref"], "DEMO")
            self.assertEqual(doc["status"], "draft")
            for key in ("inspection_date","actual_quantity","accepted_quantity","evidence_ref","reviewer"):
                self.assertIsNone(doc[key])
        with self.assertRaises(ValueError):
            build_dossier(rows, "DEMO", ["A"], date(2026,1,1), {"A":1})
