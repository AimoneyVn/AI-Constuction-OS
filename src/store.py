"""SQLite project snapshots. Every write appends one complete revision."""
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager


@contextmanager
def _connection(write=False):
    db = sqlite3.connect(os.environ.get("OS_DB", "site.db"), timeout=15)
    try:
        with db:
            db.execute("PRAGMA recursive_triggers = ON")
            db.execute("""CREATE TABLE IF NOT EXISTS project_snapshots(
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                project INTEGER NOT NULL CHECK(project > 0),
                body TEXT NOT NULL CHECK(json_valid(body)
                    AND json_extract(body,'$.id') IS project
                    AND json_type(body,'$.name') IS 'text'
                    AND length(trim(json_extract(body,'$.name'))) > 0),
                recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS snapshot_project
                          ON project_snapshots(project, sequence)""")
            for operation in ("UPDATE", "DELETE"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS prevent_{operation}
                    BEFORE {operation} ON project_snapshots
                    BEGIN SELECT RAISE(ABORT, 'immutable snapshot'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_replace
                BEFORE INSERT ON project_snapshots
                WHEN EXISTS(SELECT 1 FROM project_snapshots WHERE sequence=NEW.sequence)
                BEGIN SELECT RAISE(ABORT,'immutable snapshot'); END""")
            db.execute("""CREATE TABLE IF NOT EXISTS source_files(
                project INTEGER NOT NULL, digest TEXT NOT NULL, content BLOB NOT NULL,
                PRIMARY KEY(project,digest))""")
            for operation in ("UPDATE", "DELETE"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS source_no_{operation}
                    BEFORE {operation} ON source_files
                    BEGIN SELECT RAISE(ABORT, 'immutable source'); END""")
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def listing():
    with _connection() as db:
        return [{"id": pid, "name": name} for pid, name in db.execute("""
            SELECT project, json_extract(body,'$.name') FROM project_snapshots
            WHERE sequence IN (SELECT max(sequence) FROM project_snapshots GROUP BY project)
            ORDER BY project""")]


def _latest(db, pid):
    row = db.execute("""SELECT body FROM project_snapshots WHERE project=?
                        ORDER BY sequence DESC LIMIT 1""", (pid,)).fetchone()
    if not row:
        raise KeyError(pid)
    return json.loads(row[0])


def get(pid):
    with _connection() as db:
        return _latest(db, pid)


def history(pid):
    with _connection() as db:
        return [json.loads(row[0]) for row in db.execute(
            "SELECT body FROM project_snapshots WHERE project=? ORDER BY sequence", (pid,))]


def _append(db, pid, data):
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        raise ValueError("Thiếu tên dự án")
    body = json.dumps(dict(data, id=pid), ensure_ascii=False, allow_nan=False)
    db.execute("INSERT INTO project_snapshots(project, body) VALUES (?,?)", (pid, body))
    return json.loads(body)


def _save_file(db, pid, raw):
    if raw is not None:
        digest = hashlib.sha256(raw).hexdigest()
        db.execute("INSERT OR IGNORE INTO source_files VALUES (?,?,?)", (pid, digest, raw))


def source(pid, digest):
    with _connection() as db:
        row = db.execute("SELECT content FROM source_files WHERE project=? AND digest=?",
                         (pid, digest)).fetchone()
    if not row:
        raise KeyError(digest)
    if hashlib.sha256(row[0]).hexdigest() != digest:
        raise ValueError("Mã băm chứng từ không khớp")
    return row[0]


def create(data, raw=None):
    with _connection(write=True) as db:
        pid, = db.execute("SELECT coalesce(max(project),0)+1 FROM project_snapshots").fetchone()
        _save_file(db, pid, raw)
        return _append(db, pid, data)


def update(pid, transform, raw=None):
    with _connection(write=True) as db:
        current = _latest(db, pid)
        _save_file(db, pid, raw)
        return _append(db, current["id"], transform(current))
