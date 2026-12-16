import sqlite3
import unittest
from pathlib import Path

class DataTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.executescript((Path(__file__).resolve().parents[1]/'database/schema_v02.sql').read_text())
        self.db.executescript("""
        INSERT INTO project VALUES('p','demo');
        INSERT INTO location VALUES('l','p',NULL,'A');
        INSERT INTO contract VALUES('c','p','unit_price');
        INSERT INTO boq VALUES('b','c','m3',1000,100);
        INSERT INTO revision VALUES('r','p','synthetic','0');
        INSERT INTO package VALUES('w','p','demo');
        INSERT INTO batch VALUES('x','w','l','r');
        INSERT INTO batch_boq VALUES('x','b');
        INSERT INTO scope VALUES('s','x','b','demo');
        """)
    def tearDown(self):
        self.db.close()
    def add(self,i,k,q):
        self.db.execute("INSERT INTO event VALUES(?,?,?,?,?)",(i,'s',k,q,'synthetic'))
    def test_partial(self):
        self.add('1','executed',100)
        self.add('2','accepted',70)
        self.add('3','eligible',60)
        self.add('4','allocated',20)
        self.add('5','allocated',40)
        with self.assertRaises(sqlite3.IntegrityError): self.add('6','allocated',1)
    def test_no_acceptance_without_execution(self):
        with self.assertRaises(sqlite3.IntegrityError): self.add('1','accepted',1)
    def test_immutable(self):
        self.add('1','executed',10)
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("DELETE FROM event")
    def test_duplicate(self):
        self.add('1','executed',10)
        with self.assertRaises(sqlite3.IntegrityError): self.add('1','executed',10)

    def test_project_boundaries(self):
        self.db.executescript("""
        INSERT INTO project VALUES('other','demo2');
        INSERT INTO location VALUES('l2','other',NULL,'B');
        INSERT INTO contract VALUES('c2','other','unit_price');
        INSERT INTO boq VALUES('b2','c2','m3',1000,100);
        INSERT INTO revision VALUES('r2','other','synthetic','0');
        INSERT INTO interface VALUES('i2','other','demo',NULL);
        """)
        for statement in (
            "INSERT INTO location VALUES('bad','p','l2','bad')",
            "INSERT INTO batch VALUES('bad','w','l2','r')",
            "INSERT INTO batch VALUES('bad','w','l','r2')",
            "INSERT INTO batch_boq VALUES('x','b2')",
            "INSERT INTO interface_batch VALUES('i2','x')",
            "UPDATE contract SET project_id='other' WHERE id='c'",
            "UPDATE boq SET scale=1 WHERE id='b'",
            "UPDATE scope SET boq_id='b2' WHERE id='s'",
        ):
            with self.subTest(statement=statement):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute(statement)
        self.db.execute("INSERT INTO location VALUES('child','p','l','child')")
        self.db.execute("INSERT INTO interface VALUES('i','p','demo',NULL)")
        self.db.execute("INSERT INTO interface_batch VALUES('i','x')")

    def test_contract_ceiling_across_scopes(self):
        self.add('e','executed',120)
        self.add('a','accepted',120)
        self.add('g','eligible',80)
        self.db.execute("INSERT INTO scope VALUES('s2','x','b','second')")
        for i,k,q in [('e2','executed',50),('a2','accepted',50),('g2','eligible',20)]:
            self.db.execute("INSERT INTO event VALUES(?,?,?,?,?)",(i,'s2',k,q,'synthetic'))
        with self.assertRaisesRegex(sqlite3.IntegrityError,'contract ceiling'):
            self.db.execute("INSERT INTO event VALUES('g3','s2','eligible',1,'synthetic')")
        self.db.execute("INSERT INTO change_request VALUES('v','p','demo','pending')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO approved_quantity_variation VALUES('v1','b','v',30,'synthetic')")
        self.db.execute("UPDATE change_request SET status='approved' WHERE id='v'")
        self.db.execute("INSERT INTO approved_quantity_variation VALUES('v1','b','v',30,'synthetic')")
        self.db.execute("INSERT INTO event VALUES('g3','s2','eligible',30,'synthetic')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO approved_quantity_variation VALUES('v2','b','v',30,'synthetic')")
        for statement in ("UPDATE change_request SET status='pending' WHERE id='v'", "DELETE FROM approved_quantity_variation", "UPDATE boq SET quantity=200 WHERE id='b'"):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(statement)

    def test_replace_event_rejected(self):
        self.db.execute('PRAGMA recursive_triggers=OFF')
        self.add('e','executed',100)
        self.add('a','accepted',80)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT OR REPLACE INTO event VALUES('e','s','executed',1,'synthetic')")
        self.assertEqual(self.db.execute("SELECT qty FROM event WHERE id='e'").fetchone(),(100,))
    def test_replace_variation_rejected(self):
        self.db.execute('PRAGMA recursive_triggers=OFF')
        self.db.execute("INSERT INTO change_request VALUES('v','p','demo','approved')")
        self.db.execute("INSERT INTO approved_quantity_variation VALUES('v1','b','v',30,'synthetic')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT OR REPLACE INTO approved_quantity_variation VALUES('v2','b','v',1,'synthetic')")
        self.assertEqual(self.db.execute('SELECT id,qty FROM approved_quantity_variation').fetchone(),('v1',30))

    def test_boq_integer_storage(self):
        for scale, quantity in [(1.5, 100), (1000, 1.5), ('bad', 100), (1000, 'bad')]:
            with self.subTest(scale=scale, quantity=quantity):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute("INSERT INTO boq VALUES(?,?,?,?,?)", ('new','c','m3',scale,quantity))
        self.db.execute("INSERT INTO boq VALUES('zero','c','m3',1000,0)")

    def test_replace_boq_rejected(self):
        self.db.execute('PRAGMA recursive_triggers=OFF')
        self.add('e','executed',100)
        self.add('a','accepted',100)
        self.add('g','eligible',100)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT OR REPLACE INTO boq VALUES('b','c','m3',1,1)")
        self.assertEqual(self.db.execute("SELECT scale,quantity FROM boq WHERE id='b'").fetchone(), (1000,100))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO boq VALUES(NULL,'c','m3',1000,100)")

    def test_replace_ownership_rejected(self):
        self.db.execute('PRAGMA recursive_triggers=OFF')
        self.db.executescript("""
        INSERT INTO project VALUES('other','synthetic');
        INSERT INTO interface VALUES('i','p','synthetic',NULL);
        INSERT INTO interface_batch VALUES('i','x');
        INSERT INTO change_request VALUES('v','p','synthetic','approved');
        INSERT INTO approved_quantity_variation VALUES('v1','b','v',30,'synthetic');
        """)
        self.add('e','executed',100)
        for table, values in (
            ('location', ('l','other',None,'B')),
            ('contract', ('c','other','unit_price')),
            ('revision', ('r','other','synthetic','1')),
            ('package', ('w','other','synthetic')),
            ('batch', ('x','w','l','r')),
            ('scope', ('s','x','b','changed')),
            ('interface', ('i','other','synthetic',None)),
            ('change_request', ('v','p','synthetic','pending')),
        ):
            with self.subTest(table=table):
                before = self.db.execute(f'SELECT * FROM {table}').fetchall()
                placeholders = ','.join('?' for _ in values)
                with self.assertRaisesRegex(sqlite3.IntegrityError, 'immutable|NOT NULL constraint failed'):
                    self.db.execute(f'INSERT OR REPLACE INTO {table} VALUES({placeholders})', values)
                self.assertEqual(self.db.execute(f'SELECT * FROM {table}').fetchall(), before)
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_project_and_hidden_work_identity(self):
        self.db.execute('PRAGMA recursive_triggers=OFF')
        self.db.executescript("""
        INSERT INTO project VALUES('other','synthetic');
        INSERT INTO scope VALUES('s2','x','b','second');
        INSERT INTO hidden_work VALUES('h','s','synthetic',NULL);
        INSERT INTO change_request VALUES('v','p','synthetic','pending');
        """)
        for statement in (
            "INSERT OR REPLACE INTO project VALUES('p','changed')",
            "INSERT INTO project VALUES(NULL,'synthetic')",
            "UPDATE project SET id='new' WHERE id='other'",
            "INSERT OR REPLACE INTO hidden_work VALUES('h','s2','changed',NULL)",
            "INSERT INTO hidden_work VALUES(NULL,'s','synthetic',NULL)",
            "UPDATE hidden_work SET scope_id='s2' WHERE id='h'",
            "UPDATE hidden_work SET id='new' WHERE id='h'",
            "UPDATE change_request SET project_id='other' WHERE id='v'",
            "UPDATE change_request SET id='new' WHERE id='v'",
        ):
            with self.subTest(statement=statement):
                with self.assertRaisesRegex(sqlite3.IntegrityError, 'immutable|NOT NULL constraint failed'):
                    self.db.execute(statement)
        self.assertEqual(self.db.execute("SELECT name FROM project WHERE id='p'").fetchone(), ('demo',))
        self.assertEqual(self.db.execute("SELECT scope_id,evidence_ref FROM hidden_work WHERE id='h'").fetchone(), ('s','synthetic'))
        self.assertEqual(self.db.execute("SELECT project_id FROM change_request WHERE id='v'").fetchone(), ('p',))
        self.db.execute("UPDATE project SET name='renamed' WHERE id='p'")
        self.db.execute("UPDATE hidden_work SET evidence_ref='synthetic2' WHERE id='h'")
        self.db.execute("UPDATE change_request SET description='updated' WHERE id='v'")
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_reviewed_hidden_work_preserves_source(self):
        self.db.execute("INSERT INTO hidden_work VALUES('h','s','demo',NULL)")
        for invalid in ('', '  ', '\t\n', 'ref\0', b'blob'):
            with self.subTest(invalid=invalid), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute("UPDATE hidden_work SET review_ref=?", (invalid,))
        self.db.execute("UPDATE hidden_work SET review_ref='review'")
        for statement in (
            "UPDATE hidden_work SET review_ref=NULL",
            "UPDATE hidden_work SET review_ref='other'",
            "UPDATE hidden_work SET evidence_ref='other'",
            "DELETE FROM hidden_work",
            "INSERT OR REPLACE INTO hidden_work VALUES('h','s','other',NULL)",
        ):
            with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(statement)
        self.assertEqual(self.db.execute("SELECT * FROM hidden_work").fetchall(),
                         [('h','s','demo','review')])

    def test_referenced_revision_preserves_provenance(self):
        self.add('e','executed',10)
        for statement in (
            "UPDATE revision SET source_ref='other' WHERE id='r'",
            "UPDATE revision SET version='1' WHERE id='r'",
            "UPDATE OR REPLACE revision SET version='1' WHERE id='r'",
        ):
            with self.subTest(statement=statement):
                with self.assertRaisesRegex(sqlite3.IntegrityError,'referenced revision'):
                    self.db.execute(statement)
        self.assertEqual(self.db.execute("SELECT source_ref,version FROM revision WHERE id='r'").fetchone(),('synthetic','0'))
        self.db.execute("UPDATE revision SET version='0' WHERE id='r'")
        self.db.execute("INSERT INTO revision VALUES('new','p','synthetic','1')")
        self.db.execute("UPDATE revision SET version='2' WHERE id='new'")
        self.assertEqual(self.db.execute("SELECT version FROM revision WHERE id='new'").fetchone(),('2',))
