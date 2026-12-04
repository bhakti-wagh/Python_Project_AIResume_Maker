import re

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.models.applications import get_application, update_application_status
from app.models.database import query_db
from app.models.jobs import create_job, deactivate_job, list_jobs
from app.services.security import admin_required, csrf_token, login_required, require_csrf

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
STATUSES = ("Applied", "Interview", "Offer", "Rejected")
JOB_TYPES = ("Full-time", "Part-time", "Internship", "Contract")


@admin_bp.route("/")
@login_required
@admin_required
def index():
    return render_template(
        "admin/index.html",
        user_count=query_db("SELECT COUNT(*) AS total FROM users", one=True)["total"],
        job_count=query_db("SELECT COUNT(*) AS total FROM jobs WHERE is_active = 1", one=True)["total"],
        application_count=query_db("SELECT COUNT(*) AS total FROM applications", one=True)["total"],
        jobs=list_jobs(),
        applications=query_db(
            "SELECT a.id, a.status, a.applied_at, u.name AS user_name, u.email, "
            "j.title AS job_title, j.company FROM applications a "
            "JOIN users u ON u.id = a.user_id JOIN jobs j ON j.id = a.job_id "
            "ORDER BY a.applied_at DESC"),
        statuses=STATUSES, csrf_token=csrf_token(),
    )


@admin_bp.route("/jobs", methods=["POST"])
@login_required
@admin_required
def create_job_route():
    require_csrf()
    data = {field: request.form.get(field, "").strip()
            for field in ("title", "company", "location", "job_type", "description")}
    skills = list(dict.fromkeys(
        skill.strip() for skill in re.split(r"[,;\n]", request.form.get("skills", ""))
        if skill.strip()
    ))
    errors = []
    for field in ("title", "company", "location"):
        if not 2 <= len(data[field]) <= 100:
            errors.append("{} must contain 2–100 characters.".format(field.capitalize()))
    if data["job_type"] not in JOB_TYPES:
        errors.append("Choose a valid job type.")
    if not 30 <= len(data["description"]) <= 5000:
        errors.append("Description must contain between 30 and 5,000 characters.")
    if not skills or len(skills) > 30 or any(len(skill) > 50 for skill in skills):
        errors.append("Add between 1 and 30 skills, each no longer than 50 characters.")
    if errors:
        for error in errors:
            flash(error, "error")
        return redirect(url_for("admin.index"))
    data["skills"] = skills
    create_job(data)
    flash("Job posting created.", "success")
    return redirect(url_for("admin.index"))


@admin_bp.route("/jobs/<int:job_id>/deactivate", methods=["POST"])
@login_required
@admin_required
def deactivate_job_route(job_id):
    require_csrf()
    if not query_db("SELECT id FROM jobs WHERE id = ?", (job_id,), one=True):
        abort(404)
    deactivate_job(job_id)
    flash("Job posting removed from public search.", "success")
    return redirect(url_for("admin.index"))


@admin_bp.route("/applications/<int:application_id>/status", methods=["POST"])
@login_required
@admin_required
def update_status(application_id):
    require_csrf()
    application = get_application(application_id)
    status = request.form.get("status", "")
    if not application:
        abort(404)
    if status not in STATUSES:
        abort(400, description="Choose a valid application status.")
    update_application_status(application_id, status)
    flash("Application status updated.", "success")
    return redirect(url_for("admin.index"))
