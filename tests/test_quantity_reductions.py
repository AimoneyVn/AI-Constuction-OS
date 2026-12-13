import sqlite3
from pathlib import Path
from test_data_v02 import DataTests as BaseDataTests

class ReductionTests(BaseDataTests):
    def setUp(self):
        super().setUp()
        self.db.executescript((Path(__file__).resolve().parents[1]/'database/quantity_reductions.sql').read_text())
        self.db.execute("INSERT INTO change_request VALUES('red','p','synthetic','approved')")
    def reduce(self,q):
        self.db.execute("INSERT INTO approved_quantity_reduction VALUES('red1','b','red',?,'synthetic')",(q,))
    def test_reduced_ceiling(self):
        self.reduce(30)
        self.add('e','executed',100)
        self.add('a','accepted',100)
        self.add('g','eligible',70)
        with self.assertRaisesRegex(sqlite3.IntegrityError,'contract ceiling'): self.add('g2','eligible',1)
        self.assertEqual(self.db.execute("SELECT SUM(qty) FROM event WHERE kind='eligible'").fetchone()[0],70)
    def test_existing_eligibility(self):
        self.add('e','executed',100)
        self.add('a','accepted',100)
        self.add('g','eligible',80)
        with self.assertRaises(sqlite3.IntegrityError): self.reduce(21)
        self.reduce(20)
    def test_pending(self):
        self.db.execute("UPDATE change_request SET status='pending' WHERE id='red'")
        with self.assertRaises(sqlite3.IntegrityError): self.reduce(1)
    def test_immutable_reduction(self):
        self.reduce(10)
        for stmt in ("DELETE FROM approved_quantity_reduction","UPDATE approved_quantity_reduction SET qty=1","UPDATE change_request SET status='pending' WHERE id='red'","INSERT INTO approved_quantity_variation VALUES('v','b','red',1,'synthetic')"):
            with self.assertRaises(sqlite3.IntegrityError): self.db.execute(stmt)
    def test_negative_ceiling(self):
        with self.assertRaises(sqlite3.IntegrityError): self.reduce(101)
