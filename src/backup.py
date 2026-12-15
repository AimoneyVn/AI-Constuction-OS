"""Verified, non-overwriting SQLite backups. Restore to a fresh path offline."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .store import SCHEMA_VERSION, _migrate


def _schema(db):
    return {(kind, name, " ".join(sql.split()))
            for kind, name, sql in db.execute(
                "SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%'")}


def _verify(db):
    if db.execute("PRAGMA user_version").fetchone() != (SCHEMA_VERSION,):
        raise ValueError("Sai phiên bản SQLite của ứng dụng")
    with closing(sqlite3.connect(":memory:")) as expected:
        _migrate(expected)
        if _schema(db) != _schema(expected):
            raise ValueError("Sai cấu trúc kho dữ liệu")
    if (db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or db.execute("PRAGMA foreign_key_check").fetchone()):
        raise ValueError("Dữ liệu SQLite không toàn vẹn")
    files = {}
    for pid, digest, content in db.execute("SELECT project,digest,content FROM source_files"):
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError("Mã băm chứng từ không khớp")
        files[pid, digest] = len(content)
    projects = {row[0] for row in db.execute("SELECT id FROM web_projects")}
    found = set()
    for pid, body in db.execute("SELECT project,body FROM project_snapshots"):
        found.add(pid)
        data = json.loads(body)
        refs = [e["attachment"] for e in data.get("events", []) if e.get("attachment") is not None]
        if "boq_source" in data:
            if data["boq_source"]["sha256"] != data["boq_sha256"]:
                raise ValueError("Sai tham chiếu BOQ")
            refs.append(data["boq_source"])
        if "contract_source" in data:
            refs.append(data["contract_source"])
        for ref in refs:
            key = pid, ref["sha256"]
            if key not in files or files[key] != ref["size"]:
                raise ValueError("Thiếu hoặc sai kích thước tệp nguồn")
    if projects != found:
        raise ValueError("Tham chiếu dự án không hợp lệ")


def copy_verified(source, destination):
    """Both operations copy a consistent online snapshot then validate before publication."""
    src = Path(source).resolve(strict=True)
    dest = Path(destination)
    if not src.is_file() or not src.stat().st_size:
        raise ValueError("Nguồn SQLite không hợp lệ")
    for suffix in ("", "-wal", "-shm", "-journal"):
        if os.path.lexists(str(dest) + suffix):
            raise FileExistsError(str(dest) + suffix)
    with TemporaryDirectory(dir=dest.parent) as folder:
        tmp = Path(folder) / "copy.db"
        tmp.touch(mode=0o600)
        with closing(sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)) as reader:
            with closing(sqlite3.connect(tmp)) as writer:
                reader.backup(writer)
                _verify(writer)
        # Atomic creation on the same filesystem. An existing destination wins.
        os.link(tmp, dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("backup", "restore"))
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    try:
        copy_verified(args.source, args.destination)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
