"""Registration model functions with duplicate prevention and seat management."""

from datetime import datetime

from database.db import db_session, get_connection

VALID_STATUSES = ("Pending", "Approved", "Rejected")


def create_registration(student_id, course_id, db_path=None):
    """Submit a new Pending registration for a student and course.

    Returns (success: bool, message: str, registration_id: int | None).
    Blocks registration if the course is missing, seats are 0, or already registered.
    """
    with db_session(db_path) as conn:
        course = conn.execute(
            "SELECT course_id, title, available_seats FROM courses WHERE course_id = ?",
            (course_id,),
        ).fetchone()
        if not course:
            return False, "Selected course does not exist.", None

        existing = conn.execute(
            """
            SELECT registration_id, status FROM registrations
            WHERE student_id = ? AND course_id = ?
            """,
            (student_id, course_id),
        ).fetchone()
        if existing:
            return (
                False,
                f"You have already registered for '{course['title']}' (Current status: {existing['status']}).",
                None,
            )

        if course["available_seats"] <= 0:
            return (
                False,
                f"Registration blocked: '{course['title']}' has no available seats left.",
                None,
            )

        submission_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.execute(
            """
            INSERT INTO registrations (student_id, course_id, submission_date, status)
            VALUES (?, ?, ?, 'Pending')
            """,
            (student_id, course_id, submission_date),
        )
        return (
            True,
            f"Registration submitted for '{course['title']}'. Status is Pending admin approval.",
            cursor.lastrowid,
        )


def get_registrations_by_student(student_id, db_path=None):
    """Return all course registrations belonging to a specific student."""
    conn = get_connection(db_path)
    try:
        return conn.execute(
            """
            SELECT r.*, c.title AS course_title, c.department, c.semester,
                   c.available_seats, c.eligibility
            FROM registrations r
            JOIN courses c ON r.course_id = c.course_id
            WHERE r.student_id = ?
            ORDER BY r.submission_date DESC, r.registration_id DESC
            """,
            (student_id,),
        ).fetchall()
    finally:
        conn.close()


def get_registered_course_ids(student_id, db_path=None):
    """Return a dict mapping course_id -> status for quick lookup in the course catalog."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT course_id, status FROM registrations WHERE student_id = ?",
            (student_id,),
        ).fetchall()
        return {row["course_id"]: row["status"] for row in rows}
    finally:
        conn.close()


def get_all_registrations(search=None, status=None, course_id=None, db_path=None):
    """Return all registrations joined with student and course info for the admin panel."""
    query = """
        SELECT r.*, s.name AS student_name, s.email AS student_email, s.phone AS student_phone,
               u.login_identifier, c.title AS course_title, c.department, c.semester,
               c.available_seats
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        JOIN users u ON s.user_id = u.user_id
        JOIN courses c ON r.course_id = c.course_id
        WHERE 1=1
    """
    params = []

    if search:
        like_pattern = f"%{search.strip()}%"
        query += """
            AND (s.name LIKE ? OR s.email LIKE ? OR u.login_identifier LIKE ? OR c.title LIKE ?)
        """
        params.extend([like_pattern, like_pattern, like_pattern, like_pattern])
    if status and status in VALID_STATUSES:
        query += " AND r.status = ?"
        params.append(status)
    if course_id:
        query += " AND r.course_id = ?"
        params.append(int(course_id))

    query += " ORDER BY r.submission_date DESC, r.registration_id DESC"

    conn = get_connection(db_path)
    try:
        return conn.execute(query, params).fetchall()
    finally:
        conn.close()


def update_registration_status(registration_id, new_status, db_path=None):
    """Update a registration's status and adjust course available_seats atomically.

    - Changing non-Approved -> Approved decrements available_seats by 1 (if seats > 0).
    - Changing Approved -> non-Approved increments available_seats by 1.
    """
    if new_status not in VALID_STATUSES:
        return False, "Invalid registration status selected."

    with db_session(db_path) as conn:
        reg = conn.execute(
            """
            SELECT r.registration_id, r.status, r.course_id, c.title, c.available_seats
            FROM registrations r
            JOIN courses c ON r.course_id = c.course_id
            WHERE r.registration_id = ?
            """,
            (registration_id,),
        ).fetchone()

        if not reg:
            return False, "Registration record not found."

        old_status = reg["status"]
        if old_status == new_status:
            return True, f"Registration #{registration_id} is already marked as {new_status}."

        if old_status != "Approved" and new_status == "Approved":
            if reg["available_seats"] <= 0:
                return (
                    False,
                    f"Cannot approve: '{reg['title']}' has 0 available seats remaining.",
                )
            conn.execute(
                "UPDATE courses SET available_seats = available_seats - 1 WHERE course_id = ?",
                (reg["course_id"],),
            )
        elif old_status == "Approved" and new_status != "Approved":
            conn.execute(
                "UPDATE courses SET available_seats = available_seats + 1 WHERE course_id = ?",
                (reg["course_id"],),
            )

        conn.execute(
            "UPDATE registrations SET status = ? WHERE registration_id = ?",
            (new_status, registration_id),
        )
        return True, f"Registration #{registration_id} status updated to {new_status}."


def get_dashboard_counts(db_path=None):
    """Return summary counts for the admin dashboard."""
    conn = get_connection(db_path)
    try:
        total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        total_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        total_registrations = conn.execute("SELECT COUNT(*) FROM registrations").fetchone()[0]
        pending_count = conn.execute(
            "SELECT COUNT(*) FROM registrations WHERE status = 'Pending'"
        ).fetchone()[0]
        approved_count = conn.execute(
            "SELECT COUNT(*) FROM registrations WHERE status = 'Approved'"
        ).fetchone()[0]
        rejected_count = conn.execute(
            "SELECT COUNT(*) FROM registrations WHERE status = 'Rejected'"
        ).fetchone()[0]

        return {
            "total_students": total_students,
            "total_courses": total_courses,
            "total_registrations": total_registrations,
            "pending_count": pending_count,
            "approved_count": approved_count,
            "rejected_count": rejected_count,
        }
    finally:
        conn.close()
