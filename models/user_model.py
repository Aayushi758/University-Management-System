"""User model functions for authentication and account lookup."""

from werkzeug.security import check_password_hash, generate_password_hash

from database.db import db_session, get_connection


def create_user(login_identifier, password, role="student", db_path=None):
    """Create a new user with a securely hashed password and return its user_id."""
    password_hash = generate_password_hash(password)
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (login_identifier, password_hash, role)
            VALUES (?, ?, ?)
            """,
            (login_identifier.strip(), password_hash, role),
        )
        return cursor.lastrowid


def get_user_by_identifier(login_identifier, db_path=None):
    """Fetch a user row by login_identifier, or None if not found."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            "SELECT * FROM users WHERE login_identifier = ?",
            (login_identifier.strip(),),
        ).fetchone()
    finally:
        conn.close()


def get_user_by_id(user_id, db_path=None):
    """Fetch a user row by primary key user_id."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()


def verify_user_credentials(login_identifier, password, db_path=None):
    """Verify login_identifier and password; return user row if valid, else None."""
    user = get_user_by_identifier(login_identifier, db_path=db_path)
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None
