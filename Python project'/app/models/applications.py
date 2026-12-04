from app.models.database import get_db, query_db


def apply_to_job(user_id, job_id, resume_id=None):
    db = get_db()
    db.execute(
        "INSERT INTO applications (user_id, job_id, resume_id) VALUES (?, ?, ?)",
        (user_id, job_id, resume_id),
    )
    db.commit()


def list_applications(user_id):
    return query_db(
        "SELECT a.id, a.status, a.applied_at, j.id AS job_id, j.title, j.company, "
        "j.location, j.job_type, r.original_filename "
        "FROM applications a JOIN jobs j ON j.id = a.job_id "
        "LEFT JOIN resumes r ON r.id = a.resume_id "
        "WHERE a.user_id = ? ORDER BY a.applied_at DESC", (user_id,))


def update_application_status(application_id, status):
    db = get_db()
    db.execute("UPDATE applications SET status = ? WHERE id = ?", (status, application_id))
    db.commit()


def get_application(application_id):
    return query_db("SELECT * FROM applications WHERE id = ?", (application_id,), one=True)
