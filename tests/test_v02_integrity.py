"""Fresh V0.2 integrity regressions with recursive triggers disabled."""
import sqlite3
import unittest
from pathlib import Path


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        for name in ("schema_v02.sql", "quantity_reductions.sql"):
            self.db.executescript((Path(__file__).resolve().parents[1] / "database" / name).read_text())
        self.db.executescript("""
            PRAGMA recursive_triggers=OFF;
            INSERT INTO project VALUES ('p','Demo'), ('q','Other');
            INSERT INTO contract VALUES ('c','p','unit');
            INSERT INTO boq VALUES ('b','c','m',100,10);
            INSERT INTO location VALUES ('l','p',NULL,'Zone');
            INSERT INTO package VALUES ('w','p','Work');
            INSERT INTO revision VALUES ('r','p','demo','1');
            INSERT INTO batch VALUES ('x','w','l','r');
            INSERT INTO batch_boq VALUES ('x','b');
            INSERT INTO scope VALUES ('s','x','b','Scope');
            INSERT INTO event VALUES ('e','s','executed',1,'ref');
            INSERT INTO change_request VALUES ('v','p','Add','approved'),
                ('d','p','Deduct','approved'), ('z','p','New','pending');
            INSERT INTO approved_quantity_variation VALUES ('a','b','v',2,'ref');
            INSERT INTO approved_quantity_reduction VALUES ('h','b','d',1,'ref');
        """)

    def reject(self, sql, args=()):
        with self.subTest(sql=sql, args=args), self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(sql, args)

    def test_invalid_keys_and_sources(self):
        for value in (None, "", "  ", "\t\n", "\x00", b"x"):
            self.reject("INSERT INTO project VALUES (?,'Demo')", (value,))
            self.reject("INSERT INTO event VALUES (?,'s','executed',1,'ref')", (value,))
            self.reject("INSERT INTO event VALUES ('f','s','executed',1,?)", (value,))
        self.db.execute("UPDATE change_request SET status='approved' WHERE id='z'")
        for table in ("approved_quantity_variation", "approved_quantity_reduction"):
            self.reject(f"INSERT INTO {table} VALUES (' ','b','z',1,'ref')")
            self.reject(f"INSERT INTO {table} VALUES ('new','b','z',1,?)", ("\t",))

    def test_integer_affinity(self):
        for value in (0.5, "bad", b"1", float("inf")):
            self.reject("INSERT INTO boq VALUES ('new','c','m',?,1)", (value,))
            self.reject("INSERT INTO boq VALUES ('new','c','m',1,?)", (value,))
        self.db.execute("INSERT INTO boq VALUES ('new','c','m',1,0)")

    def test_replace_and_update_preserve_ownership(self):
        for record in (
            "contract VALUES ('c','q','unit')",
            "location VALUES ('l','q',NULL,'Zone')",
            "revision VALUES ('r','q','demo','1')",
            "package VALUES ('w','q','Work')",
            "boq VALUES ('b','c','m',1,999)",
            "scope VALUES ('s','x','b','edited')",
            "batch VALUES ('x','w','l','r')",
            "change_request VALUES ('v','p','Add','pending')",
            "change_request VALUES ('d','p','Deduct','pending')",
            "approved_quantity_reduction VALUES ('other','b','d',3,'ref')",
        ):
            self.reject("INSERT OR REPLACE INTO " + record)
        self.reject("UPDATE OR REPLACE change_request SET id='v' WHERE id='z'")
        self.reject("UPDATE OR REPLACE project SET id='p' WHERE id='q'")
        self.assertEqual(self.db.execute("SELECT quantity,scale FROM boq").fetchone(), (10, 100))
        self.assertEqual(self.db.execute("SELECT count(*) FROM change_request WHERE status='approved'").fetchone(), (2,))
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
