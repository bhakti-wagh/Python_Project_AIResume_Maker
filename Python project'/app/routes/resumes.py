from pathlib import Path
from uuid import uuid4

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from app.models.resumes import create_resume, get_resume, list_resumes
from app.services.analyzer import analyze_resume
from app.services.resume_parser import ResumeParseError, extract_text
from app.services.security import csrf_token, login_required, require_csrf

resumes_bp = Blueprint("resumes", __name__, url_prefix="/resumes")


@resumes_bp.route("/")
@login_required
def index():
    return render_template("resumes/index.html", resumes=list_resumes(session["user_id"]))


@resumes_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        require_csrf()
        uploaded = request.files.get("resume")
        if not uploaded or not uploaded.filename:
            flash("Choose a PDF or DOCX resume to upload.", "error")
            return render_template("resumes/upload.html", csrf_token=csrf_token())
        original_name = secure_filename(uploaded.filename)
        suffix = Path(original_name).suffix.lower()
        if suffix.lstrip(".") not in current_app.config["ALLOWED_EXTENSIONS"]:
            flash("Unsupported file type. Please choose a PDF or DOCX document.", "error")
            return render_template("resumes/upload.html", csrf_token=csrf_token())
        stored_name = "{}{}".format(uuid4().hex, suffix)
        destination = Path(current_app.config["UPLOAD_FOLDER"]) / stored_name
        uploaded.save(str(destination))
        try:
            text = extract_text(str(destination))
            analysis = analyze_resume(text)
            resume = create_resume(session["user_id"], original_name, stored_name, analysis)
        except ResumeParseError as error:
            destination.unlink(missing_ok=True)
            flash(str(error), "error")
            return render_template("resumes/upload.html", csrf_token=csrf_token())
        except Exception:
            destination.unlink(missing_ok=True)
            current_app.logger.exception("Resume processing failed")
            raise
        flash("Resume uploaded and analyzed successfully.", "success")
        return redirect(url_for("resumes.detail", resume_id=resume["id"]))
    return render_template("resumes/upload.html", csrf_token=csrf_token())


@resumes_bp.route("/<int:resume_id>")
@login_required
def detail(resume_id):
    resume = get_resume(resume_id, session["user_id"])
    if not resume:
        abort(404)
    return render_template("resumes/detail.html", resume=resume)
