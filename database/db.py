"""SQLite database connection and schema initialization helpers."""

from contextlib import contextmanager
import os
import sqlite3

from config import Config

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


def get_connection(db_path=None):
    """Open a SQLite connection with Row access and foreign key enforcement."""
    target_path = db_path or Config.DATABASE_PATH
    os.makedirs(os.path.dirname(target_path), exist_ok=True)

    conn = sqlite3.connect(target_path)
    # Return rows that can be accessed by column name (like a dictionary)
    conn.row_factory = sqlite3.Row
    # SQLite disables foreign keys by default; enable them on every connection
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path=None):
    """Context manager that commits on success, rolls back on error, and closes."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path=None):
    """Create all tables defined in schema.sql if they do not already exist."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
        schema_sql = schema_file.read()

    with db_session(db_path) as conn:
        conn.executescript(schema_sql)
