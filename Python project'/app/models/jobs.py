import json

from app.models.database import get_db, query_db


SAMPLE_JOBS = [
    ("Junior Python Developer", "Northstar Labs", "Remote", "Full-time",
     "Build and maintain Python web services with a collaborative engineering team.",
     ["Python", "Flask", "SQL", "Git", "REST API"]),
    ("Data Analyst Intern", "BrightPath Analytics", "New York, NY", "Internship",
     "Explore business datasets, create clear reports, and communicate data insights.",
     ["Python", "SQL", "Excel", "Data Analysis", "Statistics"]),
    ("Frontend Developer", "Cedar Digital", "Austin, TX", "Full-time",
     "Create accessible, responsive product experiences and work with API teams.",
     ["JavaScript", "HTML", "CSS", "React", "Git"]),
    ("Machine Learning Associate", "OpenField AI", "Remote", "Full-time",
     "Prepare datasets and develop practical machine learning models with Python.",
     ["Python", "Machine Learning", "Pandas", "Scikit-learn", "SQL"]),
    ("Backend Engineering Intern", "Harbor Systems", "Boston, MA", "Internship",
     "Contribute to reliable backend APIs and database-backed features.",
     ["Python", "Flask", "SQLite", "REST API", "Testing"]),
    ("Cloud Support Engineer", "Summit Cloud", "Seattle, WA", "Full-time",
     "Help teams operate secure cloud infrastructure and automate common tasks.",
     ["Linux", "AWS", "Python", "Docker", "Communication"]),
]


def seed_jobs():
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    if count == 0:
        db.executemany(
            "INSERT INTO jobs (title, company, location, job_type, description, skills_json) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [(title, company, location, kind, description, json.dumps(skills))
             for title, company, location, kind, description, skills in SAMPLE_JOBS],
        )
        db.commit()


def list_jobs(search="", location="", job_type=""):
    clauses = ["is_active = 1"]
    params = []
    if search:
        clauses.append("(title LIKE ? OR company LIKE ? OR description LIKE ? OR skills_json LIKE ?)")
        pattern = "%{}%".format(search.strip())
        params.extend([pattern] * 4)
    if location:
        clauses.append("location LIKE ?")
        params.append("%{}%".format(location.strip()))
    if job_type:
        clauses.append("job_type = ?")
        params.append(job_type)
    return query_db("SELECT * FROM jobs WHERE {} ORDER BY posted_at DESC, id DESC".format(
        " AND ".join(clauses)), params)


def get_job(job_id):
    return query_db("SELECT * FROM jobs WHERE id = ? AND is_active = 1", (job_id,), one=True)


def create_job(data):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO jobs (title, company, location, job_type, description, skills_json) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (data["title"], data["company"], data["location"], data["job_type"],
         data["description"], json.dumps(data["skills"])),
    )
    db.commit()
    return cursor.lastrowid


def deactivate_job(job_id):
    db = get_db()
    db.execute("UPDATE jobs SET is_active = 0 WHERE id = ?", (job_id,))
    db.commit()
