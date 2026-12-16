import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.demo import export
from src.modules.contract import read_docx
from src.modules.boq_import import read_xlsx
from src.modules.final_account import summarize
from src.modules.quality import review
from src.modules.settlement import settlement
from src.modules.trace import link
from src.server import Adjustment, Event, Project


class DemoTests(unittest.TestCase):
    def test_export_and_replay(self):
        with TemporaryDirectory() as tmp:
            export(tmp)
            path = Path(tmp) / "DEMO.xlsx"
            raw = path.read_bytes()
            with self.assertRaises(FileExistsError):
                export(tmp)
            self.assertEqual(path.read_bytes(), raw)
            data = json.loads((Path(tmp) / "DEMO.json").read_text(encoding="utf-8"))
            project = Project(**data["project"])
            original = (Path(tmp) / "DEMO.docx").read_bytes()
            self.assertEqual(read_docx(base64.b64encode(original).decode()), (project.contract, original))
            self.assertEqual(base64.b64decode(project.file), raw)
            rows = [dict(code=r["code"], quantity=str(r["quantity"]), price=str(r["unit_price"]))
                    for r in read_xlsx(path, sheet=project.sheet)]
            events = []
            for row in data["events"]:
                event = Event(**row).model_dump()
                link(events, event)
                events.append(event)
            scopes = review(events)
            self.assertEqual([len(s["versions"]) for s in scopes], [2, 2])
            changes = [dict(kind="adjustment", **Adjustment(**r).model_dump())
                       for r in data["adjustments"]]
            totals = settlement(summarize(rows, events), changes)
            self.assertEqual(len(totals["periods"]), 2)
            # (50 eligible - 45 allocated) × 150000 - 100000 retention
            self.assertEqual(totals["balance"], "650000.0")
