import sqlite3
from pathlib import Path


class Manifest:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS files (
                    path TEXT PRIMARY KEY,
                    sha256 TEXT NOT NULL,
                    mtime REAL NOT NULL,
                    size INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def all(self) -> dict[str, dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT path, sha256, mtime, size, chunk_count FROM files").fetchall()
        return {
            path: {"sha256": sha256, "mtime": mtime, "size": size, "chunk_count": chunk_count}
            for path, sha256, mtime, size, chunk_count in rows
        }

    def upsert(self, path: str, sha256: str, mtime: float, size: int, chunk_count: int) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO files (path, sha256, mtime, size, chunk_count, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(path) DO UPDATE SET
                    sha256=excluded.sha256,
                    mtime=excluded.mtime,
                    size=excluded.size,
                    chunk_count=excluded.chunk_count,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (path, sha256, mtime, size, chunk_count),
            )
            conn.commit()

    def remove(self, path: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM files WHERE path = ?", (path,))
            conn.commit()

    def count(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM files").fetchone()
        return int(row[0])

