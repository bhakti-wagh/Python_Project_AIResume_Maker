import io
import json
import os
import tempfile
import unittest

from docx import Document
from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app
from app.models.database import get_db, init_db
from app.models.jobs import seed_jobs


class MatcherAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.upload_path = os.path.join(self.temp_dir.name, "uploads")
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-key",
            "DATABASE": self.database_path,
            "UPLOAD_FOLDER": self.upload_path,
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            init_db()
            seed_jobs()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf(self):
        with self.client.session_transaction() as session:
            session["csrf_token"] = "test-csrf-token"
        return "test-csrf-token"

    def register(self, email="alex@example.com"):
        token = self.csrf()
        return self.client.post("/register", data={
            "csrf_token": token, "name": "Alex Morgan",
            "email": email, "password": "secure-pass-123",
        }, follow_redirects=True)

    def test_registration_hashes_password_and_dashboard_loads(self):
        response = self.register()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Good to see you", response.data)
        with self.app.app_context():
            user = get_db().execute("SELECT * FROM users WHERE email = ?",
                                    ("alex@example.com",)).fetchone()
            self.assertTrue(check_password_hash(user["password_hash"], "secure-pass-123"))
            self.assertNotEqual(user["password_hash"], "secure-pass-123")

    def test_duplicate_registration_is_rejected(self):
        self.register()
        response = self.client.post("/register", data={
            "csrf_token": self.csrf(), "name": "Alex Morgan",
            "email": "ALEX@example.com", "password": "secure-pass-123",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"already exists", response.data)

    def test_job_search_and_application_tracking(self):
        self.register()
        response = self.client.get("/jobs/?q=Python&location=Remote")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Junior Python Developer", response.data)
        with self.app.app_context():
            job_id = get_db().execute(
                "SELECT id FROM jobs WHERE title = 'Junior Python Developer'"
            ).fetchone()["id"]
        response = self.client.post(
            "/jobs/{}/apply".format(job_id),
            data={"csrf_token": self.csrf()}, follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Junior Python Developer", response.data)
        response = self.client.post(
            "/jobs/{}/apply".format(job_id),
            data={"csrf_token": self.csrf()}, follow_redirects=True,
        )
        self.assertIn(b"already applied", response.data)

    def test_resume_upload_extracts_text_and_saves_analysis(self):
        self.register()
        document = Document()
        document.add_paragraph(
            "Experience: Python developer using Flask, SQL, Git, and REST API. "
            "Education: BSc Computer Science. Projects include data analysis."
        )
        buffer = io.BytesIO()
        document.save(buffer)
        buffer.seek(0)
        response = self.client.post("/resumes/upload", data={
            "csrf_token": self.csrf(),
            "resume": (buffer, "alex-resume.docx"),
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Skills we found", response.data)
        self.assertIn(b"Python", response.data)
        with self.app.app_context():
            job_id = get_db().execute(
                "SELECT id FROM jobs WHERE title = 'Frontend Developer'"
            ).fetchone()["id"]
        response = self.client.get("/jobs/{}".format(job_id))
        self.assertIn(b"Skills to develop", response.data)
        self.assertIn(b"JavaScript", response.data)
        response = self.client.post("/assistant/message", data={
            "csrf_token": self.csrf(), "question": "What skills am I missing?",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["answer"])

    def test_admin_can_post_and_deactivate_job(self):
        with self.app.app_context():
            get_db().execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                ("Admin", "admin@example.com", generate_password_hash("admin-pass-123")),
            )
            get_db().commit()
        token = self.csrf()
        response = self.client.post("/login", data={
            "csrf_token": token, "email": "admin@example.com", "password": "admin-pass-123",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        response = self.client.post("/admin/jobs", data={
            "csrf_token": self.csrf(), "title": "QA Engineer", "company": "Test Co",
            "location": "Remote", "job_type": "Full-time",
            "description": "Help us improve the quality and reliability of our product.",
            "skills": "Testing, Python",
        }, follow_redirects=True)
        self.assertIn(b"Job posting created", response.data)
        with self.app.app_context():
            job = get_db().execute("SELECT * FROM jobs WHERE title = 'QA Engineer'").fetchone()
            self.assertEqual(json.loads(job["skills_json"]), ["Testing", "Python"])
            job_id = job["id"]
        response = self.client.post(
            "/admin/jobs/{}/deactivate".format(job_id),
            data={"csrf_token": self.csrf()}, follow_redirects=True,
        )
        self.assertIn(b"removed from public search", response.data)

    def test_resume_analysis_and_skill_matching(self):
        from app.services.analyzer import analyze_resume, extract_skills, match_score
        skills = extract_skills("My experience: Python, C++, and SQL. I use JavaScript.")
        self.assertEqual(skills, ["Python", "JavaScript", "C++", "SQL"])
        analysis = analyze_resume("Experience Python Flask SQL Git REST API projects and education.")
        self.assertGreaterEqual(analysis["score"], 25)
        self.assertGreater(match_score(["Python", "SQL"], ["Python", "SQL"]), 0)
        self.assertEqual(match_score([], []), 0)

    def test_csrf_and_private_resume_access(self):
        response = self.client.post("/logout", data={"csrf_token": "invalid"})
        self.assertEqual(response.status_code, 400)
        self.register()
        self.assertEqual(self.client.get("/resumes/9999").status_code, 404)

    def test_career_coach_requires_auth_and_answers_from_local_profile(self):
        response = self.client.post("/assistant/message", data={
            "csrf_token": self.csrf(), "question": "What should I improve?",
        })
        self.assertEqual(response.status_code, 302)
        self.register()
        response = self.client.post("/assistant/message", data={
            "csrf_token": self.csrf(), "question": "How can I improve my resume?",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("upload a PDF or DOCX resume", response.json["answer"])

    def test_career_coach_rejects_empty_and_long_prompts(self):
        self.register()
        token = self.csrf()
        empty = self.client.post("/assistant/message", data={
            "csrf_token": token, "question": "  ",
        })
        too_long = self.client.post("/assistant/message", data={
            "csrf_token": token, "question": "x" * 401,
        })
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(too_long.status_code, 400)


if __name__ == "__main__":
    unittest.main()
