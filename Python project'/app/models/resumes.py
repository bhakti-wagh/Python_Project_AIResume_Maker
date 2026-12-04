import json

from app.models.database import get_db, query_db


def create_resume(user_id, original_filename, stored_filename, analysis):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO resumes (user_id, original_filename, stored_filename, extracted_text, "
        "skills_json, score, suggestions_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, original_filename, stored_filename, analysis["text"],
         json.dumps(analysis["skills"]), analysis["score"],
         json.dumps(analysis["suggestions"])),
    )
    db.commit()
    return get_resume(cursor.lastrowid, user_id)


def get_resume(resume_id, user_id):
    row = query_db("SELECT * FROM resumes WHERE id = ? AND user_id = ?",
                   (resume_id, user_id), one=True)
    return _decode_resume(row) if row else None


def list_resumes(user_id):
    return [_decode_resume(row) for row in query_db(
        "SELECT * FROM resumes WHERE user_id = ? ORDER BY created_at DESC", (user_id,))]


def _decode_resume(row):
    result = dict(row)
    result["skills"] = json.loads(result.pop("skills_json"))
    result["suggestions"] = json.loads(result.pop("suggestions_json"))
    return result
