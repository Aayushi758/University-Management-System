"""Application configuration for the University Registration System."""

import os

# Base directory of the project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    """Central configuration values used by Flask and the database layer."""

    # Secret key is used by Flask to sign session cookies and flash messages.
    SECRET_KEY = os.environ.get("URS_SECRET_KEY", "rtu-kota-cse-ai-dev-secret-key")

    # Path to the SQLite database file inside the database/ folder.
    DATABASE_PATH = os.environ.get(
        "URS_DATABASE_PATH",
        os.path.join(BASE_DIR, "database", "university.db"),
    )
