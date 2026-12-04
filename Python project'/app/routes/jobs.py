import json
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.models.applications import apply_to_job, list_applications
from app.models.database import query_db
from app.models.jobs import get_job, list_jobs
from app.models.resumes import list_resumes
from app.services.analyzer import match_score
from app.services.security import csrf_token, login_required, require_csrf

jobs_bp = Blueprint("jobs", __name__, url_prefix="/jobs")


@jobs_bp.route("/")
def index():
    search = request.args.get("q", "").strip()[:100]
    location = request.args.get("location", "").strip()[:80]
    job_type = request.args.get("type", "").strip()
    if job_type not in ("", "Full-time", "Part-time", "Internship", "Contract"):
        job_type = ""
    jobs = list_jobs(search, location, job_type)
    user_id = session.get("user_id")
    resumes = list_resumes(user_id) if user_id else []
    resume = resumes[0] if resumes else None
    entries = []
    for job in jobs:
        skills = json.loads(job["skills_json"])
        score = match_score(resume["skills"], skills, resume["extracted_text"], job["description"]) if resume else None
        owned_skills = {skill.casefold() for skill in resume["skills"]} if resume else set()
        missing_skills = [skill for skill in skills if skill.casefold() not in owned_skills]
        entries.append({"job": job, "skills": skills, "score": score,
                        "missing_skills": missing_skills})
    entries.sort(key=lambda item: item["score"] if item["score"] is not None else -1, reverse=True)
    return render_template(
        "jobs/index.html", entries=entries, search=search, location=location,
        job_type=job_type, csrf_token=csrf_token(),
    )


@jobs_bp.route("/<int:job_id>")
def detail(job_id):
    job = get_job(job_id)
    if not job:
        abort(404)
    resumes = list_resumes(session["user_id"]) if session.get("user_id") else []
    skills = json.loads(job["skills_json"])
    owned_skills = {skill.casefold() for skill in resumes[0]["skills"]} if resumes else set()
    missing_skills = [skill for skill in skills if skill.casefold() not in owned_skills]
    return render_template("jobs/detail.html", job=job, skills=skills,
                           resumes=resumes, resume=resumes[0] if resumes else None,
                           missing_skills=missing_skills,
                           csrf_token=csrf_token())


@jobs_bp.route("/<int:job_id>/apply", methods=["POST"])
@login_required
def apply(job_id):
    require_csrf()
    job = get_job(job_id)
    if not job:
        abort(404)
    resumes = list_resumes(session["user_id"])
    resume_id = request.form.get("resume_id", type=int)
    if resume_id and not any(resume["id"] == resume_id for resume in resumes):
        abort(400, description="Select one of your own uploaded resumes.")
    if not resume_id and resumes:
        resume_id = resumes[0]["id"]
    try:
        apply_to_job(session["user_id"], job_id, resume_id)
    except sqlite3.IntegrityError:
        flash("You have already applied for this job.", "info")
    else:
        flash("Your application has been recorded.", "success")
    return redirect(url_for("jobs.tracker"))


@jobs_bp.route("/applications")
@login_required
def tracker():
    return render_template("jobs/applications.html",
                           applications=list_applications(session["user_id"]))
