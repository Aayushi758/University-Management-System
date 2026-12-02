"""Student portal routes: dashboard, profile, course catalog, registration, and status."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.course_model import (
    get_all_courses,
    get_course_by_id,
    get_distinct_departments,
)
from models.registration_model import (
    create_registration,
    get_registered_course_ids,
    get_registrations_by_student,
)
from models.student_model import (
    create_student,
    get_student_by_email,
    get_student_by_user_id,
    update_student,
)
from routes import current_db_path
from routes.auth_routes import login_required, role_required
from utils.validators import validate_student_profile

student_bp = Blueprint("student", __name__, url_prefix="/student")


def _get_current_student():
    """Fetch only the currently logged-in student's profile (prevents horizontal access)."""
    return get_student_by_user_id(session["user_id"], db_path=current_db_path())


@student_bp.route("/dashboard")
@login_required
@role_required("student")
def dashboard():
    """Student home page showing profile summary and registration status overview."""
    db_path = current_db_path()
    student = _get_current_student()
    registrations = (
        get_registrations_by_student(student["student_id"], db_path=db_path)
        if student
        else []
    )

    counts = {
        "total": len(registrations),
        "pending": sum(1 for r in registrations if r["status"] == "Pending"),
        "approved": sum(1 for r in registrations if r["status"] == "Approved"),
        "rejected": sum(1 for r in registrations if r["status"] == "Rejected"),
    }
    return render_template(
        "student/dashboard.html",
        student=student,
        registrations=registrations[:5],
        counts=counts,
    )


@student_bp.route("/profile", methods=["GET", "POST"])
@login_required
@role_required("student")
def profile():
    """Create, view, or update the logged-in student's own profile."""
    db_path = current_db_path()
    student = _get_current_student()
    courses = get_all_courses(db_path=db_path)

    if request.method == "POST":
        errors = validate_student_profile(request.form)
        email = (request.form.get("email") or "").strip().lower()
        programme_id_raw = (request.form.get("programme_id") or "").strip()
        programme_id = int(programme_id_raw) if programme_id_raw.isdigit() else None

        existing_email = get_student_by_email(email, db_path=db_path)
        if existing_email and (not student or existing_email["student_id"] != student["student_id"]):
            errors.append("This email address is already registered to another student.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "student/profile.html",
                    student=student,
                    courses=courses,
                    form=request.form,
                ),
                400,
            )

        if student:
            update_student(
                student_id=student["student_id"],
                name=request.form.get("name"),
                email=email,
                phone=request.form.get("phone"),
                date_of_birth=request.form.get("date_of_birth"),
                programme_id=programme_id,
                db_path=db_path,
            )
            flash("Your profile has been updated successfully.", "success")
        else:
            create_student(
                user_id=session["user_id"],
                name=request.form.get("name"),
                email=email,
                phone=request.form.get("phone"),
                date_of_birth=request.form.get("date_of_birth"),
                programme_id=programme_id,
                db_path=db_path,
            )
            flash("Your student profile has been created successfully.", "success")

        return redirect(url_for("student.profile"))

    return render_template(
        "student/profile.html",
        student=student,
        courses=courses,
        form=dict(student) if student else {},
    )


@student_bp.route("/courses")
@login_required
@role_required("student")
def courses():
    """Browse available courses with filters, seat counts, and registration status."""
    db_path = current_db_path()
    student = _get_current_student()

    search = (request.args.get("search") or "").strip()
    department = (request.args.get("department") or "").strip()
    semester_raw = (request.args.get("semester") or "").strip()
    semester = int(semester_raw) if semester_raw.isdigit() else None

    course_list = get_all_courses(
        department=department or None,
        semester=semester,
        search=search or None,
        db_path=db_path,
    )
    departments = get_distinct_departments(db_path=db_path)
    registered_map = (
        get_registered_course_ids(student["student_id"], db_path=db_path)
        if student
        else {}
    )

    return render_template(
        "student/courses.html",
        courses=course_list,
        departments=departments,
        registered_map=registered_map,
        filters={"search": search, "department": department, "semester": semester_raw},
    )


@student_bp.route("/register", methods=["GET", "POST"])
@login_required
@role_required("student")
def register_course():
    """Course registration form with server-side validation, duplicate & seat checks."""
    db_path = current_db_path()
    student = _get_current_student()
    if not student:
        flash("Please complete your student profile before registering for a course.", "warning")
        return redirect(url_for("student.profile"))

    all_courses = get_all_courses(db_path=db_path)
    registered_map = get_registered_course_ids(student["student_id"], db_path=db_path)
    selected_course_id = (
        request.form.get("course_id")
        or request.args.get("course_id")
        or ""
    ).strip()

    if request.method == "POST":
        errors = validate_student_profile(request.form)

        if not selected_course_id.isdigit():
            errors.append("Please select a valid course to register.")
        else:
            course = get_course_by_id(int(selected_course_id), db_path=db_path)
            if not course:
                errors.append("Selected course was not found.")

        email = (request.form.get("email") or "").strip().lower()
        existing_email = get_student_by_email(email, db_path=db_path)
        if existing_email and existing_email["student_id"] != student["student_id"]:
            errors.append("This email address is already used by another student.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "student/register.html",
                    student=student,
                    courses=all_courses,
                    registered_map=registered_map,
                    selected_course_id=selected_course_id,
                    form=request.form,
                ),
                400,
            )

        # Keep student profile synced with validated contact details from the form
        update_student(
            student_id=student["student_id"],
            name=request.form.get("name"),
            email=email,
            phone=request.form.get("phone"),
            date_of_birth=request.form.get("date_of_birth"),
            programme_id=student["programme_id"],
            db_path=db_path,
        )

        success, message, _reg_id = create_registration(
            student_id=student["student_id"],
            course_id=int(selected_course_id),
            db_path=db_path,
        )
        if not success:
            flash(message, "danger")
            return (
                render_template(
                    "student/register.html",
                    student=student,
                    courses=all_courses,
                    registered_map=registered_map,
                    selected_course_id=selected_course_id,
                    form=request.form,
                ),
                400,
            )

        flash(message, "success")
        return redirect(url_for("student.registrations"))

    return render_template(
        "student/register.html",
        student=student,
        courses=all_courses,
        registered_map=registered_map,
        selected_course_id=selected_course_id,
        form=dict(student),
    )


@student_bp.route("/registrations")
@login_required
@role_required("student")
def registrations():
    """Display the logged-in student's course registrations and approval status."""
    db_path = current_db_path()
    student = _get_current_student()
    reg_list = (
        get_registrations_by_student(student["student_id"], db_path=db_path)
        if student
        else []
    )
    return render_template(
        "student/registrations.html",
        student=student,
        registrations=reg_list,
    )
