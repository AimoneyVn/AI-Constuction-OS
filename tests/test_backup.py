import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src import store
from src.backup import copy_verified


class BackupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "site.db"
        self.dest = self.path.with_name("copy.db")
        env = patch.dict(os.environ, OS_DB=str(self.path))
        env.start()
        self.addCleanup(env.stop)
        self.digest = hashlib.sha256(b"abc").hexdigest()

    def test_live_copy_and_recovery(self):
        p = store.create(dict(name="A", boq_sha256=self.digest,
                              boq_source=dict(sha256=self.digest, size=3)), b"abc")
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        store.update(1, lambda d: dict(d, name="B"))
        recovered = self.path.with_name("restored.db")
        for op, src, dst in [("backup", self.path, self.dest), ("restore", self.dest, recovered)]:
            subprocess.run([sys.executable, "-m", "src.backup", op, src, dst], check=True)
        with patch.dict(os.environ, OS_DB=str(recovered)):
            self.assertEqual(store.history(1), [p, dict(p, name="B")])
            self.assertEqual(store.source(1, self.digest), b"abc")
        with self.assertRaises(FileExistsError):
            copy_verified(self.dest, self.path)

    def test_missing_and_corrupt(self):
        store.create(dict(name="A", events=[dict(attachment=dict(sha256=self.digest, size=3))]))
        with self.assertRaisesRegex(ValueError, "tệp nguồn"):
            copy_verified(self.path, self.dest)
        with store._connection(True) as db:
            db.execute("INSERT INTO source_files VALUES(1,?,?)", (self.digest, b"bad"))
        with self.assertRaisesRegex(ValueError, "băm"):
            copy_verified(self.path, self.dest)
        self.assertFalse(self.dest.exists())

    def test_invalid_schema(self):
        store.create(dict(name="A"))
        with store._connection(True) as db:
            db.execute("DROP TRIGGER source_no_replace")
        with self.assertRaisesRegex(ValueError, "cấu trúc"):
            copy_verified(self.path, self.dest)
        self.assertFalse(self.dest.exists())
