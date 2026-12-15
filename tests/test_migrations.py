import hashlib
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from src import store


class MigrationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "db")
        env = patch.dict(os.environ, OS_DB=path)
        env.start()
        self.addCleanup(env.stop)
        self.db = sqlite3.connect(path)
        self.addCleanup(self.db.close)
        self.digest = hashlib.sha256(b"abc").hexdigest()

    def legacy(self, pid):
        with self.db as db:
            db.execute("""CREATE TABLE project_snapshots(sequence INTEGER PRIMARY KEY,
                       project INTEGER, body TEXT, recorded_at TEXT)""")
            db.execute("""INSERT INTO project_snapshots VALUES
                       (1,7,'{"name":"A","id":7}','old')""")
            db.execute("CREATE TABLE source_files(project INTEGER,digest TEXT,content BLOB)")
            db.execute("INSERT INTO source_files VALUES (?,?,?)", (pid, self.digest, b"abc"))

    def test_upgrade(self):
        self.legacy(7)
        self.assertEqual(store.source(7, self.digest), b"abc")
        store.update(7, lambda p: dict(p, name="B"), b"abc")
        self.assertEqual([r["name"] for r in store.history(7)], ["A", "B"])
        self.assertEqual(store.create({"name": "C"})["id"], 8)
        with self.assertRaises(sqlite3.IntegrityError), self.db:
            self.db.execute("INSERT OR REPLACE INTO source_files SELECT * FROM source_files")
        with self.assertRaises(sqlite3.IntegrityError), store._connection(True) as db:
            db.execute("INSERT INTO source_files VALUES (999,'x',X'00')")

    def test_rollback(self):
        self.legacy(9)
        with self.assertRaises(sqlite3.IntegrityError):
            store.listing()
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT content FROM source_files").fetchone(), (b"abc",))
        self.assertFalse(self.db.execute("SELECT 1 FROM sqlite_master WHERE name='web_projects'").fetchone())

    def test_future(self):
        self.db.execute("PRAGMA user_version=999")
        with self.assertRaises(ValueError):
            store.listing()
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone(), (999,))

    def test_concurrent_retry(self):
        data = dict(actor="a", name="M")
        with ThreadPoolExecutor(5) as pool:
            results = list(pool.map(lambda i: store.create(
                dict(data, recorded=str(i)), b"a", import_key="K"), range(10)))
        self.assertEqual(results, [results[0]] * 10)
        self.assertEqual(store.history(1), [results[0]])
        for project, raw in [(dict(data, name="N"), b"a"), (data, b"b")]:
            with self.assertRaises(ValueError):
                store.create(project, raw, import_key="K")
        self.assertEqual(store.create(dict(data, actor="b"), b"a", import_key="K")["id"], 2)
        self.assertEqual(store.create(data, b"a")["id"], 3)
