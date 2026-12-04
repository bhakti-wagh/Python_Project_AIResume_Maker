import json

from flask import Blueprint, render_template, session

from app.models.applications import list_applications
from app.models.database import query_db
from app.models.jobs import list_jobs
from app.models.resumes import list_resumes
from app.services.analyzer import match_score
from app.services.security import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def home():
    if session.get("user_id"):
        from flask import redirect, url_for
        return redirect(url_for("dashboard.index"))
    return render_template("home.html")


@dashboard_bp.route("/dashboard")
@login_required
def index():
    user_id = session["user_id"]
    resumes = list_resumes(user_id)
    applications = list_applications(user_id)
    latest = resumes[0] if resumes else None
    recommendations = []
    if latest:
        for job in list_jobs():
            skills = json.loads(job["skills_json"])
            score = match_score(latest["skills"], skills, latest["extracted_text"], job["description"])
            if score:
                recommendations.append({"job": job, "skills": skills, "score": score})
        recommendations.sort(key=lambda item: item["score"], reverse=True)
    return render_template(
        "dashboard/index.html", resumes=resumes, applications=applications,
        latest=latest, recommendations=recommendations[:3],
        active_jobs=query_db("SELECT COUNT(*) AS total FROM jobs WHERE is_active = 1", one=True)["total"],
    )
