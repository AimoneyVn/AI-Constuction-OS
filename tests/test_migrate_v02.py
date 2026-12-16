from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from src.migrate_v02 import SCHEMA, migrate


class MigrateV02(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = root / "before.db"
        self.destination = root / "after.db"
        with closing(sqlite3.connect(self.source)) as db:
            db.executescript((SCHEMA / "schema_v02.sql").read_text(encoding="utf-8"))
            db.executescript((SCHEMA / "quantity_reductions.sql").read_text(encoding="utf-8"))
            db.executescript("""
            INSERT INTO project VALUES('p','DEMO');
            INSERT INTO location VALUES('z','p',NULL,'Khu');
            INSERT INTO location VALUES('a','p','z','Hạng mục');
            INSERT INTO contract VALUES('c','p','unit');
            INSERT INTO boq VALUES('b','c','m²',1000,100);
            INSERT INTO package VALUES('w','p','DEMO');
            INSERT INTO revision VALUES('r','p','DEMO','V1');
            INSERT INTO batch VALUES('x','w','a','r');
            INSERT INTO batch_boq VALUES('x','b');
            INSERT INTO scope VALUES('s','x','b','DEMO');
            INSERT INTO change_request VALUES('dc','p','DEMO','approved');
            INSERT INTO approved_quantity_reduction VALUES('g','b','dc',10,'DEMO');
            INSERT INTO event VALUES('z','s','executed',110,'DEMO');
            INSERT INTO event VALUES('y','s','accepted',100,'DEMO');
            INSERT INTO event VALUES('b','s','eligible',90,'DEMO');
            INSERT INTO event VALUES('a','s','allocated',75,'DEMO');
            """)

    def test_rebuild(self):
        before = self.source.read_bytes()
        migrate(self.source, self.destination)
        self.assertEqual(before, self.source.read_bytes())
        with closing(sqlite3.connect(self.destination)) as db:
            self.assertEqual(db.execute("SELECT qty FROM event WHERE id='a'").fetchone(), (75,))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO event VALUES('e','s','eligible',1,'DEMO')")
        with self.assertRaises(FileExistsError):
            migrate(self.source, self.destination)

    def test_unknown_data_not_dropped(self):
        with closing(sqlite3.connect(self.source)) as db:
            db.execute("CREATE TABLE extra(id INTEGER)")
        with self.assertRaises(ValueError):
            migrate(self.source, self.destination)
        self.assertFalse(self.destination.exists())
