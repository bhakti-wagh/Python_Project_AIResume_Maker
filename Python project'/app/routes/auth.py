import re

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.models.users import create_user, get_user_by_email
from app.services.security import csrf_token, require_csrf

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        require_csrf()
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        errors = []
        if not 2 <= len(name) <= 80:
            errors.append("Name must contain between 2 and 80 characters.")
        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors.append("Enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must contain at least 8 characters.")
        if get_user_by_email(email):
            errors.append("An account with that email already exists.")
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("auth/register.html", csrf_token=csrf_token())
        user = create_user(name, email, generate_password_hash(password))
        session.clear()
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]
        csrf_token()
        flash("Your account is ready. Welcome!", "success")
        return redirect(url_for("dashboard.index"))
    return render_template("auth/register.html", csrf_token=csrf_token())


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        require_csrf()
        user = get_user_by_email(request.form.get("email", "").strip())
        if not user or not check_password_hash(user["password_hash"], request.form.get("password", "")):
            flash("Email or password is incorrect.", "error")
            return render_template("auth/login.html", csrf_token=csrf_token())
        session.clear()
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]
        csrf_token()
        return redirect(url_for("dashboard.index"))
    return render_template("auth/login.html", csrf_token=csrf_token())


@auth_bp.route("/logout", methods=["POST"])
def logout():
    require_csrf()
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
