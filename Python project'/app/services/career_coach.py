import json

from app.models.applications import list_applications
from app.models.jobs import list_jobs
from app.models.resumes import list_resumes
from app.services.analyzer import match_score


def _ranked_jobs(resume):
    results = []
    owned = {skill.casefold() for skill in resume["skills"]}
    for job in list_jobs():
        skills = json.loads(job["skills_json"])
        results.append({
            "job": job,
            "skills": skills,
            "missing": [skill for skill in skills if skill.casefold() not in owned],
            "score": match_score(
                resume["skills"], skills, resume["extracted_text"], job["description"]
            ),
        })
    return sorted(results, key=lambda item: item["score"], reverse=True)


def answer_question(user_id, question):
    """Return local, resume-aware career guidance without external AI requests."""
    prompt = question.casefold()
    resumes = list_resumes(user_id)
    resume = resumes[0] if resumes else None
    jobs = _ranked_jobs(resume) if resume else []

    if not resume:
        return (
            "I can personalize suggestions once you upload a PDF or DOCX resume. "
            "For now, explore Find jobs or add a resume from your dashboard."
        )

    if any(word in prompt for word in ("missing", "gap", "learn", "skill", "develop")):
        if not jobs:
            return "There are no active job listings to compare right now. Check back after new roles are posted."
        best = jobs[0]
        if not best["missing"]:
            return (
                "Your detected skills cover the listed requirements for "
                "{} at {}. Keep tailoring your experience to the role.".format(
                    best["job"]["title"], best["job"]["company"]
                )
            )
        return (
            "For your strongest current match, {} at {}, consider building experience with: {}. "
            "These are listed requirements not detected in your resume, not a judgment of your ability."
        ).format(best["job"]["title"], best["job"]["company"], ", ".join(best["missing"][:6]))

    if any(word in prompt for word in ("job", "role", "match", "recommend", "career")):
        if not jobs:
            return "There are no active roles to recommend right now. Try browsing again later."
        picks = [
            "{} at {} ({}% match)".format(item["job"]["title"], item["job"]["company"], item["score"])
            for item in jobs[:3]
        ]
        return "Based on your latest resume, start with: {}. Open Find jobs to compare skills and review each listing.".format(
            "; ".join(picks)
        )

    if any(word in prompt for word in ("interview", "prepare", "question", "practice")):
        applications = list_applications(user_id)
        if applications:
            target = applications[0]["title"]
        elif jobs:
            target = jobs[0]["job"]["title"]
        else:
            target = "your next role"
        skills = ", ".join(resume["skills"][:4]) or "your strongest skills"
        return (
            "For a {} interview, prepare a concise example that shows how you used {} "
            "to solve a real problem. Practice explaining the situation, your actions, and the result; "
            "then prepare two questions about the team and its goals."
        ).format(target, skills)

    if any(word in prompt for word in ("improv", "resume", "score", "feedback", "strong")):
        suggestions = resume["suggestions"][:3]
        return "Your latest resume completeness snapshot is {}/100. {} These are practical prompts, not a hiring score.".format(
            resume["score"], " ".join(suggestions)
        )

    return (
        "I can help you review resume improvements, identify skill gaps, find matching roles, "
        "or prepare for an interview. Try one of the suggested prompts below."
    )
