"""Route blueprints and shared request helpers."""

from flask import current_app


def current_db_path():
    """Return the active database path from Flask app config (supports test DBs)."""
    return current_app.config.get("DATABASE_PATH")
