"""Automated test suite for the University Registration System."""

import os
import tempfile

import pytest

from app import create_app
from database.seed import seed_database
from models.course_model import get_all_courses, get_course_by_id
from models.registration_model import create_registration


@pytest.fixture()
def test_env():
    """Provide an isolated seeded Flask test client and temporary SQLite database."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    seed_database(db_path=db_path, reset=True)
    app = create_app(db_path=db_path)
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client, db_path

    if os.path.exists(db_path):
        os.remove(db_path)


def login_as(client, login_identifier, password):
    """Helper to sign in a user through the /login endpoint."""
    return client.post(
        "/login",
        data={"login_identifier": login_identifier, "password": password},
        follow_redirects=True,
    )


# ---------------------------------------------------------------------------
# 1. Input Validation Tests
# ---------------------------------------------------------------------------

def test_signup_rejects_invalid_email_phone_and_password(test_env):
    client, _ = test_env
    res = client.post(
        "/signup",
        data={
            "login_identifier": "24RTU101",
            "name": "Karan Mehta",
            "email": "not-an-email",
            "phone": "12345",
            "date_of_birth": "2005-05-10",
            "password": "123",
            "confirm_password": "456",
        },
    )
    assert res.status_code == 400
    assert b"valid email address" in res.data
    assert b"10-digit mobile number" in res.data
    assert b"at least 6 characters" in res.data


def test_student_profile_rejects_future_dob(test_env):
    client, _ = test_env
    login_as(client, "23RTU001", "Student@123")
    res = client.post(
        "/student/profile",
        data={
            "name": "Aarav Sharma",
            "email": "aarav.sharma@rtu.ac.in",
            "phone": "9876543210",
            "date_of_birth": "2099-01-01",
        },
    )
    assert res.status_code == 400
    assert b"must be in the past" in res.data


def test_admin_course_rejects_invalid_semester_and_negative_seats(test_env):
    client, _ = test_env
    login_as(client, "admin", "Admin@123")
    res = client.post(
        "/admin/courses/add",
        data={
            "title": "Invalid Course",
            "department": "CSE",
            "semester": "9",
            "available_seats": "-5",
            "eligibility": "None",
        },
    )
    assert res.status_code == 400
    assert b"Semester must be between 1 and 8" in res.data
    assert b"cannot be negative" in res.data


# ---------------------------------------------------------------------------
# 2. Duplicate Prevention & Seat Availability Tests
# ---------------------------------------------------------------------------

def test_duplicate_signup_identifier_and_email_blocked(test_env):
    client, _ = test_env
    res = client.post(
        "/signup",
        data={
            "login_identifier": "23RTU001",
            "name": "Duplicate Student",
            "email": "aarav.sharma@rtu.ac.in",
            "phone": "9876543210",
            "date_of_birth": "2004-08-15",
            "password": "Password@1",
            "confirm_password": "Password@1",
        },
    )
    assert res.status_code == 400
    assert b"already registered" in res.data
    assert b"already exists" in res.data


def test_duplicate_course_registration_blocked(test_env):
    client, db_path = test_env
    login_as(client, "23RTU001", "Student@123")

    # 23RTU001 is already registered for course_id=1 in seed data
    res = client.post(
        "/student/register",
        data={
            "course_id": "1",
            "name": "Aarav Sharma",
            "email": "aarav.sharma@rtu.ac.in",
            "phone": "9876543210",
            "date_of_birth": "2004-08-15",
        },
    )
    assert res.status_code == 400
    assert b"already registered" in res.data

    # Also verify model-level duplicate check
    ok, msg, reg_id = create_registration(1, 1, db_path=db_path)
    assert ok is False
    assert reg_id is None
    assert "already registered" in msg


def test_full_course_blocks_student_registration(test_env):
    client, _ = test_env
    login_as(client, "23RTU001", "Student@123")

    # course_id=6 is seeded with available_seats=0
    res = client.post(
        "/student/register",
        data={
            "course_id": "6",
            "name": "Aarav Sharma",
            "email": "aarav.sharma@rtu.ac.in",
            "phone": "9876543210",
            "date_of_birth": "2004-08-15",
        },
    )
    assert res.status_code == 400
    assert b"no available seats left" in res.data


# ---------------------------------------------------------------------------
# 3. CRUD & Seat Workflow Tests
# ---------------------------------------------------------------------------

def test_student_profile_update_and_new_registration(test_env):
    client, _ = test_env
    login_as(client, "23RTU001", "Student@123")

    prof_res = client.post(
        "/student/profile",
        data={
            "name": "Aarav K. Sharma",
            "email": "aarav.sharma@rtu.ac.in",
            "phone": "9876543211",
            "date_of_birth": "2004-08-15",
            "programme_id": "1",
        },
        follow_redirects=True,
    )
    assert prof_res.status_code == 200
    assert b"profile has been updated" in prof_res.data

    reg_res = client.post(
        "/student/register",
        data={
            "course_id": "2",
            "name": "Aarav K. Sharma",
            "email": "aarav.sharma@rtu.ac.in",
            "phone": "9876543211",
            "date_of_birth": "2004-08-15",
        },
        follow_redirects=True,
    )
    assert reg_res.status_code == 200
    assert b"Deep Learning" in reg_res.data
    assert b"Pending" in reg_res.data


def test_admin_course_crud_and_registration_approval(test_env):
    client, db_path = test_env
    login_as(client, "admin", "Admin@123")

    # Create
    res_add = client.post(
        "/admin/courses/add",
        data={
            "title": "B.Tech CSE (AI) - Computer Vision",
            "department": "CSE-AI",
            "semester": "7",
            "available_seats": "15",
            "eligibility": "Deep Learning pass",
        },
        follow_redirects=True,
    )
    assert res_add.status_code == 200
    assert b"Computer Vision" in res_add.data

    new_cid = max(c["course_id"] for c in get_all_courses(db_path=db_path))

    # Update
    res_edit = client.post(
        f"/admin/courses/{new_cid}/edit",
        data={
            "title": "B.Tech CSE (AI) - Applied Vision",
            "department": "CSE-AI",
            "semester": "7",
            "available_seats": "18",
            "eligibility": "DL completed",
        },
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    assert b"Applied Vision" in res_edit.data

    # Approve registration #2 (course_id=5) -> seats should decrement by 1
    seats_before = get_course_by_id(5, db_path=db_path)["available_seats"]
    res_approve = client.post(
        "/admin/registrations/2/status",
        data={"status": "Approved"},
        follow_redirects=True,
    )
    assert res_approve.status_code == 200
    assert get_course_by_id(5, db_path=db_path)["available_seats"] == seats_before - 1

    # Reject previously approved registration -> seat should be restored
    client.post(
        "/admin/registrations/2/status",
        data={"status": "Rejected"},
        follow_redirects=True,
    )
    assert get_course_by_id(5, db_path=db_path)["available_seats"] == seats_before

    # Delete
    res_del = client.post(f"/admin/courses/{new_cid}/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert b"Course deleted successfully" in res_del.data


# ---------------------------------------------------------------------------
# 4. Access Control Tests
# ---------------------------------------------------------------------------

def test_unauthenticated_redirects_and_role_isolation(test_env):
    client, _ = test_env

    # Unauthenticated users redirected to /login
    assert client.get("/student/dashboard").status_code == 302
    assert client.get("/admin/dashboard").status_code == 302

    # Student cannot access admin routes and cannot see other students' data
    login_as(client, "23RTU001", "Student@123")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/admin/courses").status_code == 403
    assert client.get("/admin/students").status_code == 403
    assert client.get("/admin/registrations").status_code == 403

    own_regs = client.get("/student/registrations")
    assert b"Priya Rathore" not in own_regs.data

    # Admin cannot access student-only routes
    client.get("/logout")
    login_as(client, "admin", "Admin@123")
    assert client.get("/student/dashboard").status_code == 403
    assert client.get("/student/profile").status_code == 403


# ---------------------------------------------------------------------------
# 5. Usability & Navigation Tests
# ---------------------------------------------------------------------------

def test_flash_messages_filters_and_404_page(test_env):
    client, _ = test_env

    # Invalid login shows friendly message
    bad_login = client.post(
        "/login",
        data={"login_identifier": "admin", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401
    assert b"Invalid Login ID or Password" in bad_login.data

    # Non-existent route shows custom 404 page
    not_found = client.get("/non-existent-page")
    assert not_found.status_code == 404
    assert b"Page Not Found" in not_found.data

    # Student course filter works cleanly
    login_as(client, "23RTU001", "Student@123")
    filtered = client.get("/student/courses?department=CSE-AI&semester=5")
    assert filtered.status_code == 200
    assert b"Machine Learning" in filtered.data
