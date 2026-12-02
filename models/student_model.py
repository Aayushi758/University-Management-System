"""Student profile model functions for creation, lookup, update, and search."""

from database.db import db_session, get_connection


def create_student(user_id, name, email, phone, date_of_birth, programme_id=None, db_path=None):
    """Create a student profile linked to user_id and return its student_id."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO students (user_id, name, email, phone, date_of_birth, programme_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                name.strip(),
                email.strip().lower(),
                phone.strip(),
                date_of_birth.strip(),
                programme_id or None,
            ),
        )
        return cursor.lastrowid


def get_student_by_user_id(user_id, db_path=None):
    """Fetch a student profile (with programme title) using their user_id."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            """
            SELECT s.*, u.login_identifier, c.title AS programme_title
            FROM students s
            JOIN users u ON s.user_id = u.user_id
            LEFT JOIN courses c ON s.programme_id = c.course_id
            WHERE s.user_id = ?
            """,
            (user_id,),
        ).fetchone()
    finally:
        conn.close()


def get_student_by_id(student_id, db_path=None):
    """Fetch a student profile by primary key student_id."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            """
            SELECT s.*, u.login_identifier, c.title AS programme_title
            FROM students s
            JOIN users u ON s.user_id = u.user_id
            LEFT JOIN courses c ON s.programme_id = c.course_id
            WHERE s.student_id = ?
            """,
            (student_id,),
        ).fetchone()
    finally:
        conn.close()


def get_student_by_email(email, db_path=None):
    """Check if a student profile already uses the given email address."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            "SELECT * FROM students WHERE LOWER(email) = LOWER(?)",
            (email.strip(),),
        ).fetchone()
    finally:
        conn.close()


def update_student(student_id, name, email, phone, date_of_birth, programme_id=None, db_path=None):
    """Update an existing student's profile details."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE students
            SET name = ?, email = ?, phone = ?, date_of_birth = ?, programme_id = ?
            WHERE student_id = ?
            """,
            (
                name.strip(),
                email.strip().lower(),
                phone.strip(),
                date_of_birth.strip(),
                programme_id or None,
                student_id,
            ),
        )
        return cursor.rowcount > 0


def get_all_students(search=None, programme_id=None, db_path=None):
    """Return all students for the admin view, with optional search and programme filter."""
    query = """
        SELECT s.*, u.login_identifier, c.title AS programme_title,
               (SELECT COUNT(*) FROM registrations r WHERE r.student_id = s.student_id) AS registration_count
        FROM students s
        JOIN users u ON s.user_id = u.user_id
        LEFT JOIN courses c ON s.programme_id = c.course_id
        WHERE 1=1
    """
    params = []

    if search:
        like_pattern = f"%{search.strip()}%"
        query += " AND (s.name LIKE ? OR s.email LIKE ? OR s.phone LIKE ? OR u.login_identifier LIKE ?)"
        params.extend([like_pattern, like_pattern, like_pattern, like_pattern])
    if programme_id:
        query += " AND s.programme_id = ?"
        params.append(int(programme_id))

    query += " ORDER BY s.student_id DESC"

    conn = get_connection(db_path)
    try:
        return conn.execute(query, params).fetchall()
    finally:
        conn.close()
