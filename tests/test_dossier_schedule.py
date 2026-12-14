import unittest
from datetime import date
from src.modules.dossier_schedule import build_schedule, diary_forms

class ScheduleTests(unittest.TestCase):
    def test_sequential_and_no_fabricated_actuals(self):
        rows = [dict(boq_code="A", work="Synthetic A"), dict(boq_code="B", work="Synthetic B")]
        plan = build_schedule(rows, date(2026, 1, 1), {"A":2,"B":1})
        self.assertEqual(plan[1]["planned_start"], date(2026,1,3))
        forms = diary_forms(plan)
        self.assertEqual(len(forms), 3)
        self.assertTrue(all(f["actual_work"] is None for f in forms))
        with self.assertRaises(ValueError):
            build_schedule(rows, date(2026,1,1), {"A":0})
