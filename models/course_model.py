"""Course/Programme model functions for catalog and CRUD management."""

from database.db import db_session, get_connection


def create_course(title, department, semester, available_seats, eligibility, db_path=None):
    """Insert a new course and return its course_id."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO courses (title, department, semester, available_seats, eligibility)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title.strip(), department.strip(), int(semester), int(available_seats), eligibility.strip()),
        )
        return cursor.lastrowid


def get_all_courses(department=None, semester=None, search=None, db_path=None):
    """Return courses ordered by semester and title, with optional filters."""
    query = "SELECT * FROM courses WHERE 1=1"
    params = []

    if department:
        query += " AND department = ?"
        params.append(department.strip())
    if semester:
        query += " AND semester = ?"
        params.append(int(semester))
    if search:
        like_pattern = f"%{search.strip()}%"
        query += " AND (title LIKE ? OR department LIKE ? OR eligibility LIKE ?)"
        params.extend([like_pattern, like_pattern, like_pattern])

    query += " ORDER BY semester ASC, title ASC"

    conn = get_connection(db_path)
    try:
        return conn.execute(query, params).fetchall()
    finally:
        conn.close()


def get_course_by_id(course_id, db_path=None):
    """Fetch a single course by course_id."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            "SELECT * FROM courses WHERE course_id = ?",
            (course_id,),
        ).fetchone()
    finally:
        conn.close()


def update_course(course_id, title, department, semester, available_seats, eligibility, db_path=None):
    """Update an existing course record; return True if a row was updated."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE courses
            SET title = ?, department = ?, semester = ?, available_seats = ?, eligibility = ?
            WHERE course_id = ?
            """,
            (
                title.strip(),
                department.strip(),
                int(semester),
                int(available_seats),
                eligibility.strip(),
                course_id,
            ),
        )
        return cursor.rowcount > 0


def delete_course(course_id, db_path=None):
    """Delete a course by ID; return True if deleted."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM courses WHERE course_id = ?",
            (course_id,),
        )
        return cursor.rowcount > 0


def get_distinct_departments(db_path=None):
    """Return sorted list of unique department names for filter dropdowns."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT DISTINCT department FROM courses ORDER BY department ASC"
        ).fetchall()
        return [row["department"] for row in rows]
    finally:
        conn.close()
