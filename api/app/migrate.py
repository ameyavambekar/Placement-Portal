"""Bring the database up to date: python -m app.migrate"""

from .config import load_settings
from .db import connect, migrate

if __name__ == "__main__":
    conn = connect(load_settings())
    try:
        applied = migrate(conn)
    finally:
        conn.close()
    print("Applied: " + ", ".join(applied) if applied else "Already up to date.")
