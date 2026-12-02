"""Administrator portal routes: dashboard, course CRUD, student & registration management."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.course_model import (
    create_course,
    delete_course,
    get_all_courses,
    get_course_by_id,
    get_distinct_departments,
    update_course,
)
from models.registration_model import (
    VALID_STATUSES,
    get_all_registrations,
    get_dashboard_counts,
    update_registration_status,
)
from models.student_model import get_all_students
from routes import current_db_path
from routes.auth_routes import login_required, role_required
from utils.validators import validate_course_form

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@login_required
@role_required("admin")
def dashboard():
    """Admin overview showing counts and recent pending registrations."""
    db_path = current_db_path()
    counts = get_dashboard_counts(db_path=db_path)
    pending_registrations = get_all_registrations(status="Pending", db_path=db_path)[:5]
    return render_template(
        "admin/dashboard.html",
        counts=counts,
        pending_registrations=pending_registrations,
    )


@admin_bp.route("/courses")
@login_required
@role_required("admin")
def courses():
    """List and search/filter all courses for administration."""
    db_path = current_db_path()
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
    return render_template(
        "admin/courses.html",
        courses=course_list,
        departments=departments,
        filters={"search": search, "department": department, "semester": semester_raw},
    )


@admin_bp.route("/courses/add", methods=["GET", "POST"])
@login_required
@role_required("admin")
def add_course():
    """Create a new course/programme."""
    if request.method == "POST":
        errors = validate_course_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template("admin/course_form.html", mode="add", form=request.form),
                400,
            )

        create_course(
            title=request.form.get("title"),
            department=request.form.get("department"),
            semester=int(request.form.get("semester")),
            available_seats=int(request.form.get("available_seats")),
            eligibility=request.form.get("eligibility"),
            db_path=current_db_path(),
        )
        flash("Course added successfully.", "success")
        return redirect(url_for("admin.courses"))

    return render_template("admin/course_form.html", mode="add", form={})


@admin_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def edit_course(course_id):
    """Edit an existing course/programme."""
    db_path = current_db_path()
    course = get_course_by_id(course_id, db_path=db_path)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for("admin.courses"))

    if request.method == "POST":
        errors = validate_course_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "admin/course_form.html",
                    mode="edit",
                    course=course,
                    form=request.form,
                ),
                400,
            )

        update_course(
            course_id=course_id,
            title=request.form.get("title"),
            department=request.form.get("department"),
            semester=int(request.form.get("semester")),
            available_seats=int(request.form.get("available_seats")),
            eligibility=request.form.get("eligibility"),
            db_path=db_path,
        )
        flash("Course updated successfully.", "success")
        return redirect(url_for("admin.courses"))

    return render_template(
        "admin/course_form.html",
        mode="edit",
        course=course,
        form=dict(course),
    )


@admin_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_course_view(course_id):
    """Delete a course by ID."""
    deleted = delete_course(course_id, db_path=current_db_path())
    if deleted:
        flash("Course deleted successfully.", "info")
    else:
        flash("Course not found or already deleted.", "warning")
    return redirect(url_for("admin.courses"))


@admin_bp.route("/students")
@login_required
@role_required("admin")
def students():
    """View, search, and filter all registered students."""
    db_path = current_db_path()
    search = (request.args.get("search") or "").strip()
    programme_raw = (request.args.get("programme_id") or "").strip()
    programme_id = int(programme_raw) if programme_raw.isdigit() else None

    student_list = get_all_students(
        search=search or None,
        programme_id=programme_id,
        db_path=db_path,
    )
    all_courses = get_all_courses(db_path=db_path)
    return render_template(
        "admin/students.html",
        students=student_list,
        courses=all_courses,
        filters={"search": search, "programme_id": programme_raw},
    )


@admin_bp.route("/registrations")
@login_required
@role_required("admin")
def registrations():
    """View, search, and filter all student course registrations."""
    db_path = current_db_path()
    search = (request.args.get("search") or "").strip()
    status = (request.args.get("status") or "").strip()
    course_raw = (request.args.get("course_id") or "").strip()
    course_id = int(course_raw) if course_raw.isdigit() else None

    reg_list = get_all_registrations(
        search=search or None,
        status=status or None,
        course_id=course_id,
        db_path=db_path,
    )
    all_courses = get_all_courses(db_path=db_path)
    return render_template(
        "admin/registrations.html",
        registrations=reg_list,
        courses=all_courses,
        valid_statuses=VALID_STATUSES,
        filters={"search": search, "status": status, "course_id": course_raw},
    )


@admin_bp.route("/registrations/<int:registration_id>/status", methods=["POST"])
@login_required
@role_required("admin")
def update_status(registration_id):
    """Approve, reject, or reset a registration's status and adjust course seats."""
    new_status = (request.form.get("status") or "").strip()
    success, message = update_registration_status(
        registration_id=registration_id,
        new_status=new_status,
        db_path=current_db_path(),
    )
    flash(message, "success" if success else "danger")

    next_url = request.form.get("next") or url_for("admin.registrations")
    return redirect(next_url)
