# AI Resume and Job Matcher

A complete educational Flask application for resume analysis, skill-aware job discovery, and application tracking.

## Features

- Candidate registration and sign-in with Werkzeug password hashing
- Private PDF/DOCX upload (5 MB limit) and automatic text extraction
- Skill detection, explainable resume completeness score, and improvement suggestions
- Job matching using skill coverage and TF-IDF text similarity
- Job search by keyword, location, and employment type
- Application tracking with duplicate-application protection
- A private, local career coach for resume feedback, skill gaps, role matches, and interview prep
- Administrator dashboard for job posting and application status management
- SQLite persistence, CSRF-protected forms, responsive interface, and starter job data

The match score is an educational decision-support signal, not a hiring decision. The career coach uses local rules and your saved profile; it does not call an external AI service. OCR for scanned image PDFs is not included.

## Project Architecture

```text
.
├── run.py                  # Local development entry point
├── config.py               # Paths and application configuration
├── requirements.txt
├── app/
│   ├── __init__.py          # App factory and CLI commands
│   ├── schema.sql           # SQLite schema
│   ├── models/              # SQLite data access
│   ├── routes/              # Auth, dashboard, resume, jobs, admin
│   ├── services/            # Parsing, NLP/matching, form security
│   ├── templates/           # Jinja pages
│   └── static/{css,js,images}/
├── database/                # SQLite database generated at setup
├── uploads/                 # Private resume storage; never serve publicly
├── tests/                   # Automated tests
└── documentation/           # Project report, diagrams, schema, test plan
```

## Requirements

- Python 3.10+ (Python 3.11 or later recommended)
- pip
- Supported on Windows, macOS, and Linux

## Install and run

Open PowerShell in the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:SECRET_KEY = [guid]::NewGuid().ToString() + [guid]::NewGuid().ToString()
python -m flask --app run.py init-db --seed
python run.py
```

Open `http://127.0.0.1:5000`. If PowerShell blocks environment activation, run `.venv\Scripts\python.exe` instead of `python`; activation is optional.

On macOS/Linux, use `python3 -m venv .venv`, `source .venv/bin/activate`, and set the secret with `export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"`.

The database and upload directories are created automatically. The `init-db --seed` command inserts sample job listings once; re-running it does not duplicate them. Set a stable, unpredictable `SECRET_KEY` in the environment for any deployment. Do not use Flask's development server in production.

## Create an administrator

Initialize the database first, then run:

```powershell
python -m flask --app run.py create-admin
```

Enter an email and a password of at least eight characters when prompted. The password is securely hashed before it is stored. Candidate accounts are created from the registration page.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

The test suite uses a temporary SQLite database and upload directory; it does not modify your development database.

## Database and uploads

The SQLite file is `database/app.sqlite3` by default. Override with `DATABASE_PATH`. Override resume storage with `UPLOAD_FOLDER`. Do not place uploads under `static/`, publish them through a web server, or commit actual resumes. The configured maximum upload is 5 MB.

## Export the source project

From the project directory in PowerShell, create a clean ZIP while excluding the virtual environment, generated database, uploaded personal data, and Python caches:

```powershell
Compress-Archive -Path app,config.py,run.py,requirements.txt,README.md,documentation,tests,database\.gitkeep,uploads\.gitkeep,uploads\README.txt,.gitignore -DestinationPath AI-Resume-Job-Matcher.zip -Force
```

If you prefer the full folder, copy the project directory while excluding `.venv`, `__pycache__`, `database\*.sqlite3`, and private files in `uploads`. For a submission, include your source and documentation, not personal resume data or the local environment.

## Documentation

The [project report](documentation/project-report.md) includes the abstract, problem statement, objectives, requirements, architecture, ER diagram, DFD, database schema, test cases, and future scope.

## Notes for beginners

- `run.py` creates the Flask app; `app/__init__.py` registers routes and CLI commands.
- `app/routes/` handles web requests; `app/models/` contains SQL access; `app/services/` contains parsing and analysis logic.
- `app/schema.sql` is the authoritative database definition.
- Job match scores reward required-skill overlap (80%) and document/description text similarity (20%). The skills vocabulary is defined in `app/services/analyzer.py`.
- Uploaded resumes remain private and the app only displays extracted text/analysis. The original file is not offered through a public download route.
