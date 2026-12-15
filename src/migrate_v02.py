"""Copy an existing standalone V0.2 ledger into a new, hardened SQLite file."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


SCHEMA = Path(__file__).resolve().parents[1] / "database"
ORDER = ("project", "contract", "boq", "location", "package", "revision", "batch",
         "batch_boq", "scope", "interface", "interface_batch", "hidden_work",
         "change_request", "approved_quantity_variation", "approved_quantity_reduction", "event")


def _read(db, table):
    # Table identifiers only come from ORDER, never from command-line arguments.
    if table == "location":
        return db.execute("""WITH RECURSIVE tree(id,depth) AS (
            SELECT id,0 FROM location WHERE parent_id IS NULL
            UNION ALL SELECT l.id,t.depth+1 FROM location l JOIN tree t ON l.parent_id=t.id
        ) SELECT l.* FROM location l JOIN tree t USING(id) ORDER BY t.depth""")
    if table == "event":
        return db.execute("""SELECT * FROM event ORDER BY CASE kind WHEN 'executed' THEN 1
            WHEN 'accepted' THEN 2 WHEN 'eligible' THEN 3 WHEN 'allocated' THEN 4 END""")
    return db.execute(f"SELECT * FROM {table}")


def migrate(source, destination):
    source = Path(source).resolve(strict=True)
    dest = Path(destination)
    if any(os.path.lexists(str(dest) + suffix) for suffix in ("", "-wal", "-shm", "-journal")):
        raise FileExistsError(dest)
    with TemporaryDirectory(dir=dest.parent) as folder:
        stage = Path(folder) / "v02.db"
        stage.touch(mode=0o600)
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as old, \
                closing(sqlite3.connect(stage)) as new:
            old.execute("PRAGMA trusted_schema=OFF")
            old.execute("BEGIN")
            tables = {r[0] for r in old.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            extension = "approved_quantity_reduction" in tables
            if tables != set(ORDER) - (set() if extension else {"approved_quantity_reduction"}):
                raise ValueError("Nguồn phải là sổ V0.2 độc lập đúng cấu trúc")
            if old.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or old.execute(
                    "PRAGMA foreign_key_check").fetchone():
                raise ValueError("Sổ nguồn không toàn vẹn")
            new.executescript((SCHEMA / "schema_v02.sql").read_text(encoding="utf-8"))
            if extension:
                new.executescript((SCHEMA / "quantity_reductions.sql").read_text(encoding="utf-8"))
            with new:
                for name in ORDER:
                    if name not in tables:
                        continue
                    columns = [r[1] for r in new.execute(f"PRAGMA table_info({name})")]
                    if columns != [r[1] for r in old.execute(f"PRAGMA table_info({name})")]:
                        raise ValueError(f"Cột không tương thích trong {name}")
                    params = ",".join("?" for _ in columns)
                    new.executemany(f"INSERT INTO {name} VALUES ({params})", _read(old, name))
                    # Verify every stored value, including scaled integer quantities.
                    sql = f"SELECT * FROM {name} ORDER BY 1,2"
                    if any(a != b for a, b in zip(old.execute(sql), new.execute(sql), strict=True)):
                        raise ValueError(f"Sai lệch dữ liệu trong {name}")
                if new.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("Sai liên kết sau chuyển đổi")
        os.link(stage, dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    migrate(args.source, args.destination)
