import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from src import store


class StoreTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "projects.db")
        env = patch.dict(os.environ, OS_DB=self.path)
        env.start()
        self.addCleanup(env.stop)
        self.first = store.create({"name": "Dự án", "count": 0})

    def test_scope_and_rollback(self):
        with self.assertRaises(KeyError):
            store.get(2)
        other = store.create({"name": "B", "id": 1})
        store.update(1, lambda data: dict(data, name="A", id=2))
        with self.assertRaises(ValueError):
            store.update(1, lambda data: dict(data, name=" "))
        self.assertEqual(store.listing(), [{"id": 1, "name": "A"}, other])
        self.assertEqual(store.history(2), [other])
        self.assertEqual(store.history(1), [self.first, store.get(1)])

    def test_serialized(self):
        def increment(_):
            return store.update(1, lambda data: dict(data, count=data["count"] + 1))
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(increment, range(15)))
        self.assertEqual([r["count"] for r in store.history(1)], list(range(16)))

    def test_sql_immutable(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        for sql in ("UPDATE project_snapshots SET project=project",
                    "DELETE FROM project_snapshots",
                    "INSERT OR REPLACE INTO project_snapshots SELECT * FROM project_snapshots"):
            with self.assertRaises(sqlite3.IntegrityError), db:
                db.execute(sql)
        self.assertEqual(store.history(1), [self.first])
