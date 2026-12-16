"""SQLite project snapshots. Every write appends one complete revision."""
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager


SCHEMA_VERSION = 1


def _migrate(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version == SCHEMA_VERSION:
        return
    if version != 0:
        raise ValueError("Phiên bản cơ sở dữ liệu không được hỗ trợ")
    # Use individual statements to keep DDL and legacy data copy atomic.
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
    db.execute("""CREATE TABLE web_projects(
        id INTEGER PRIMARY KEY, actor TEXT, import_key TEXT, fingerprint TEXT,
        UNIQUE(actor, import_key))""")
    db.execute("INSERT INTO web_projects(id) SELECT DISTINCT project FROM project_snapshots")
    db.execute("""CREATE TRIGGER snapshot_project_exists BEFORE INSERT ON project_snapshots
        WHEN NOT EXISTS(SELECT 1 FROM web_projects WHERE id=NEW.project)
        BEGIN SELECT RAISE(ABORT,'unknown project'); END""")
    db.execute("""CREATE TABLE sources_v1(
        project INTEGER NOT NULL REFERENCES web_projects(id),
        digest TEXT NOT NULL, content BLOB NOT NULL,
        PRIMARY KEY(project,digest)) WITHOUT ROWID""")
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_files'").fetchone():
        db.execute("INSERT INTO sources_v1 SELECT project,digest,content FROM source_files")
        db.execute("DROP TABLE source_files")
    db.execute("ALTER TABLE sources_v1 RENAME TO source_files")
    for table in ("source_files", "web_projects"):
        for operation in ("UPDATE", "DELETE"):
            db.execute(f"""CREATE TRIGGER {table}_no_{operation}
                BEFORE {operation} ON {table}
                BEGIN SELECT RAISE(ABORT, 'immutable record'); END""")
    db.execute("""CREATE TRIGGER source_no_replace BEFORE INSERT ON source_files
        WHEN EXISTS(SELECT 1 FROM source_files WHERE project=NEW.project AND digest=NEW.digest)
        BEGIN SELECT RAISE(ABORT,'immutable source'); END""")
    db.execute("""CREATE TRIGGER project_no_replace BEFORE INSERT ON web_projects
        WHEN EXISTS(SELECT 1 FROM web_projects WHERE id=NEW.id
                    OR (actor=NEW.actor AND import_key=NEW.import_key))
        BEGIN SELECT RAISE(ABORT,'immutable project'); END""")
    db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


@contextmanager
def _connection(write=False):
    db = sqlite3.connect(os.environ.get("OS_DB", "site.db"), timeout=15)
    try:
        with db:
            db.execute("PRAGMA recursive_triggers = ON")
            db.execute("PRAGMA foreign_keys = ON")
            if write or db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
                db.execute("BEGIN IMMEDIATE")
                _migrate(db)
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
        if not db.execute("SELECT 1 FROM source_files WHERE project=? AND digest=?",
                          (pid, digest)).fetchone():
            db.execute("INSERT INTO source_files VALUES (?,?,?)", (pid, digest, raw))


def source(pid, digest):
    with _connection() as db:
        row = db.execute("SELECT content FROM source_files WHERE project=? AND digest=?",
                         (pid, digest)).fetchone()
    if not row:
        raise KeyError(digest)
    if hashlib.sha256(row[0]).hexdigest() != digest:
        raise ValueError("Mã băm chứng từ không khớp")
    return row[0]


def create(data, raw=None, *, import_key=None, contract_raw=None):
    actor = fingerprint = None
    if import_key is not None:
        if not isinstance(import_key, str) or not import_key.strip():
            raise ValueError("Thiếu khóa nhập")
        actor = data.get("actor", "local")
        if not isinstance(actor, str) or not actor.strip():
            raise ValueError("Thiếu người nhập")
        payload = {k: v for k, v in data.items() if k not in ("actor", "recorded")}
        digest = None if raw is None else hashlib.sha256(raw).hexdigest()
        # The built-in fixture is a server-owned command, with regenerated
        # workbook timestamps. A retry of that command returns its first result.
        canonical = ("demo-v1" if data.get("demo") is True else
                     json.dumps([payload, digest], sort_keys=True, allow_nan=False))
        fingerprint = hashlib.sha256(canonical.encode()).hexdigest()
    with _connection(write=True) as db:
        if import_key is not None:
            prior = db.execute("""SELECT id,fingerprint FROM web_projects
                               WHERE actor=? AND import_key=?""", (actor, import_key)).fetchone()
            if prior:
                if prior[1] != fingerprint:
                    raise ValueError("Khóa nhập đã dùng với nội dung khác")
                return _latest(db, prior[0])
        pid = db.execute("""INSERT INTO web_projects(actor,import_key,fingerprint)
                            VALUES (?,?,?)""", (actor, import_key, fingerprint)).lastrowid
        _save_file(db, pid, raw)
        _save_file(db, pid, contract_raw)
        return _append(db, pid, data)


def update(pid, transform, raw=None):
    with _connection(write=True) as db:
        current = _latest(db, pid)
        _save_file(db, pid, raw)
        return _append(db, current["id"], transform(current))


def revisions(pid):
    """Compact audit index. A revision belongs to exactly one project."""
    with _connection() as db:
        rows = db.execute("""SELECT sequence, json_extract(body,'$.recorded'),
                            json_extract(body,'$.actor'), json_extract(body,'$.operation')
                            FROM project_snapshots WHERE project=? ORDER BY sequence DESC""", (pid,))
        return [dict(revision=seq, recorded=stamp, actor=actor, operation=op)
                for seq, stamp, actor, op in rows]


def revision(pid, sequence):
    with _connection() as db:
        row = db.execute("SELECT body FROM project_snapshots WHERE project=? AND sequence=?",
                         (pid, sequence)).fetchone()
    if not row:
        raise KeyError(sequence)
    return json.loads(row[0])
