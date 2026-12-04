import os
import sqlite3
from pathlib import Path

import click
from flask import Flask, render_template
from werkzeug.exceptions import BadRequest

from config import Config
from app.models.database import close_db, init_db, query_db
from app.services.security import csrf_token


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    app.config["DEBUG"] = os.environ.get("FLASK_DEBUG", "0") == "1"
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    app.context_processor(lambda: {"csrf_token": csrf_token()})

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.jobs import jobs_bp
    from app.routes.resumes import resumes_bp
    from app.routes.admin import admin_bp
    from app.routes.assistant import assistant_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(resumes_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(assistant_bp)

    @app.cli.command("init-db")
    @click.option("--seed", is_flag=True, help="Add example jobs for development.")
    def init_db_command(seed):
        """Create the database schema and optionally load sample jobs."""
        init_db()
        if seed:
            from app.models.jobs import seed_jobs
            seed_jobs()
        click.echo("Database initialized.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin_command(email, password):
        """Create an administrator account."""
        import re
        from werkzeug.security import generate_password_hash
        email = email.lower().strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
            raise click.ClickException("Enter a valid email address (maximum 254 characters).")
        if len(password) < 8:
            raise click.ClickException("Password must contain at least 8 characters.")
        if query_db("SELECT id FROM users WHERE email = ?", (email,), one=True):
            raise click.ClickException("An account with that email already exists.")
        from app.models.database import get_db
        db = get_db()
        db.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
            (email.split("@")[0], email, generate_password_hash(password)),
        )
        db.commit()
        click.echo("Administrator account created.")

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(400)
    def bad_request(error):
        message = error.description if isinstance(error, BadRequest) else "The submitted request is invalid."
        return render_template("errors/400.html", message=message), 400

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(413)
    def file_too_large(_error):
        return render_template("errors/413.html"), 413

    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        app.logger.exception("Database operation failed: %s", error)
        return render_template("errors/500.html"), 500

    return app
