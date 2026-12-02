"""Authentication routes (login, signup, logout) and access-control decorators."""

from functools import wraps
import sqlite3

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from models.course_model import get_all_courses
from models.student_model import create_student, get_student_by_email
from models.user_model import create_user, get_user_by_identifier, verify_user_credentials
from routes import current_db_path
from utils.validators import validate_signup_form

auth_bp = Blueprint("auth", __name__)


def login_required(view_func):
    """Decorator that redirects unauthenticated users to the login page."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)

    return wrapped_view


def role_required(required_role):
    """Decorator that restricts a route to a specific role ('student' or 'admin')."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))
            if session.get("role") != required_role:
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator


def _redirect_by_role(role):
    """Send logged-in users to their own portal based on role."""
    if role == "admin":
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("student.dashboard"))


@auth_bp.route("/")
def index():
    """Landing redirect: send logged-in users to their dashboard, else login."""
    if "user_id" in session:
        return _redirect_by_role(session.get("role"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate student or administrator credentials and start a session."""
    if "user_id" in session:
        return _redirect_by_role(session.get("role"))

    if request.method == "POST":
        login_identifier = (request.form.get("login_identifier") or "").strip()
        password = request.form.get("password") or ""

        if not login_identifier or not password:
            flash("Please enter both your Login ID and Password.", "danger")
            return render_template("auth/login.html", login_identifier=login_identifier), 400

        user = verify_user_credentials(login_identifier, password, db_path=current_db_path())
        if not user:
            flash("Invalid Login ID or Password. Please try again.", "danger")
            return render_template("auth/login.html", login_identifier=login_identifier), 401

        # Store minimal identity details in Flask's signed session cookie
        session.clear()
        session["user_id"] = user["user_id"]
        session["login_identifier"] = user["login_identifier"]
        session["role"] = user["role"]

        flash(f"Welcome back, {user['login_identifier']}!", "success")
        return _redirect_by_role(user["role"])

    return render_template("auth/login.html")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    """Register a new student account and create their student profile."""
    if "user_id" in session:
        return _redirect_by_role(session.get("role"))

    db_path = current_db_path()
    courses = get_all_courses(db_path=db_path)

    if request.method == "POST":
        errors = validate_signup_form(request.form)

        login_identifier = (request.form.get("login_identifier") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        programme_id_raw = (request.form.get("programme_id") or "").strip()
        programme_id = int(programme_id_raw) if programme_id_raw.isdigit() else None

        if not errors:
            if get_user_by_identifier(login_identifier, db_path=db_path):
                errors.append("That Login ID is already registered. Please choose another or log in.")
            if get_student_by_email(email, db_path=db_path):
                errors.append("An account with this email address already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template("auth/signup.html", courses=courses, form=request.form),
                400,
            )

        try:
            user_id = create_user(
                login_identifier=login_identifier,
                password=request.form.get("password"),
                role="student",
                db_path=db_path,
            )
            create_student(
                user_id=user_id,
                name=request.form.get("name"),
                email=email,
                phone=request.form.get("phone"),
                date_of_birth=request.form.get("date_of_birth"),
                programme_id=programme_id,
                db_path=db_path,
            )
        except sqlite3.IntegrityError:
            flash("Could not create account due to duplicate or invalid data.", "danger")
            return render_template("auth/signup.html", courses=courses, form=request.form), 400

        flash("Account created successfully! Please log in with your credentials.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/signup.html", courses=courses, form={})


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    """Clear the active user session and return to the login page."""
    session.clear()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("auth.login"))
