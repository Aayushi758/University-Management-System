"""Server-side validation helpers for student profiles, auth, and courses."""

from datetime import datetime
import re

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[6-9]\d{9}$")  # Standard 10-digit Indian mobile number
LOGIN_ID_REGEX = re.compile(r"^[A-Za-z0-9._@-]{3,40}$")


def validate_signup_form(form):
    """Validate student signup form fields and return a list of error strings."""
    errors = []

    login_identifier = (form.get("login_identifier") or "").strip()
    password = form.get("password") or ""
    confirm_password = form.get("confirm_password") or ""

    if not login_identifier:
        errors.append("Login ID (Roll No. or Username) is required.")
    elif not LOGIN_ID_REGEX.match(login_identifier):
        errors.append("Login ID must be 3-40 characters (letters, digits, ., _, @, -).")

    if not password or len(password) < 6:
        errors.append("Password must be at least 6 characters long.")
    if password != confirm_password:
        errors.append("Password and Confirm Password do not match.")

    errors.extend(validate_student_profile(form))
    return errors


def validate_student_profile(form):
    """Validate student profile fields (used in both signup and profile update)."""
    errors = []

    name = (form.get("name") or "").strip()
    email = (form.get("email") or "").strip()
    phone = (form.get("phone") or "").strip()
    date_of_birth = (form.get("date_of_birth") or "").strip()

    if not name or len(name) < 2:
        errors.append("Full name is required (at least 2 characters).")

    if not email or not EMAIL_REGEX.match(email):
        errors.append("Please enter a valid email address (e.g., name@rtu.ac.in).")

    if not phone or not PHONE_REGEX.match(phone):
        errors.append("Phone number must be a valid 10-digit mobile number starting with 6-9.")

    if not date_of_birth:
        errors.append("Date of birth is required.")
    else:
        try:
            dob = datetime.strptime(date_of_birth, "%Y-%m-%d").date()
            if dob >= datetime.today().date():
                errors.append("Date of birth must be in the past.")
        except ValueError:
            errors.append("Date of birth must be in YYYY-MM-DD format.")

    return errors


def validate_course_form(form):
    """Validate course creation/editing form inputs."""
    errors = []

    title = (form.get("title") or "").strip()
    department = (form.get("department") or "").strip()
    semester_raw = (form.get("semester") or "").strip()
    seats_raw = (form.get("available_seats") or "").strip()
    eligibility = (form.get("eligibility") or "").strip()

    if not title or len(title) < 3:
        errors.append("Course title is required (at least 3 characters).")
    if not department:
        errors.append("Department is required.")
    if not eligibility:
        errors.append("Eligibility criteria is required.")

    try:
        semester = int(semester_raw)
        if not 1 <= semester <= 8:
            errors.append("Semester must be between 1 and 8.")
    except ValueError:
        errors.append("Semester must be a valid integer (1-8).")

    try:
        seats = int(seats_raw)
        if seats < 0:
            errors.append("Available seats cannot be negative.")
    except ValueError:
        errors.append("Available seats must be a non-negative integer.")

    return errors
