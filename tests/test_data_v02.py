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
