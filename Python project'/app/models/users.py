from app.models.database import get_db, query_db


def create_user(name, email, password_hash):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email.lower().strip(), password_hash),
    )
    db.commit()
    return query_db("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,), one=True)


def get_user_by_email(email):
    return query_db("SELECT * FROM users WHERE email = ?", (email.lower().strip(),), one=True)


def get_user_by_id(user_id):
    return query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)
