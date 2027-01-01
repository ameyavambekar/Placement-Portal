"""Database access. TursoDB speaks SQLite's SQL, so a plain SQLite file stands in
for it on a developer's computer and in tests. Nothing outside this file knows which
of the two is in use."""

import socket
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import turso_serverless

from .config import Settings

MIGRATIONS_DIR = Path(__file__).parent / "migrations"

IntegrityErrors = (sqlite3.IntegrityError, turso_serverless.IntegrityError)


def connect(settings: Settings) -> Any:
    # isolation_level=None turns off implicit transactions in both drivers, so
    # transaction() below is the only thing that starts one.
    if settings.uses_turso:
        # The Turso driver has no timeout of its own and would wait for ever.
        socket.setdefaulttimeout(20)
        conn = turso_serverless.connect(
            settings.database_url,
            auth_token=settings.database_token,
            isolation_level=None,
        )
        conn.row_factory = turso_serverless.Row
        return conn
    Path(settings.database_url).parent.mkdir(parents=True, exist_ok=True)
    # FastAPI may run one request's steps on different threads, one at a time.
    conn = sqlite3.connect(
        settings.database_url, isolation_level=None, check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction(conn: Any) -> Iterator[None]:
    """Save everything in the block, or nothing if it fails."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.rollback()
        raise
    conn.commit()


def migrate(conn: Any) -> list[str]:
    """Apply the numbered .sql files that this database has not had yet."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations "
        "(name TEXT PRIMARY KEY, applied_at INTEGER NOT NULL)"
    )
    done = {row["name"] for row in conn.execute("SELECT name FROM schema_migrations")}
    applied = []
    for file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if file.name in done:
            continue
        try:
            conn.executescript(
                f"BEGIN IMMEDIATE;\n{file.read_text(encoding='utf-8')}\n"
                "INSERT INTO schema_migrations (name, applied_at) "
                f"VALUES ('{file.name}', {int(time.time())});\nCOMMIT;"
            )
        except Exception:
            conn.rollback()
            raise
        applied.append(file.name)
    return applied
