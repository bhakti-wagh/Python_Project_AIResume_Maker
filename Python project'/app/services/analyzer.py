import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


SKILL_CATALOG = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "SQL", "SQLite",
    "HTML", "CSS", "React", "Flask", "Django", "REST API", "Git", "Linux",
    "AWS", "Azure", "Docker", "Kubernetes", "Pandas", "NumPy", "Scikit-learn",
    "Machine Learning", "Data Analysis", "Statistics", "Excel", "Communication",
    "Project Management", "Leadership", "Testing", "Problem Solving", "Pytorch",
    "TensorFlow", "NLP", "Power BI", "Tableau", "PostgreSQL", "MongoDB",
]


def extract_skills(text):
    """Match catalog skills as whole terms, avoiding common substring false positives."""
    normalized = text.casefold()
    found = []
    for skill in SKILL_CATALOG:
        pattern = r"(?<![\w+#])" + re.escape(skill.casefold()) + r"(?![\w+#])"
        if re.search(pattern, normalized):
            found.append(skill)
    return found


def analyze_resume(text):
    skills = extract_skills(text)
    words = re.findall(r"\b[\w+#.-]+\b", text)
    sections = ["experience", "education", "skills", "projects"]
    present_sections = [section for section in sections
                        if re.search(r"\b" + section + r"\b", text, re.IGNORECASE)]
    score = min(100, 25 + min(len(skills) * 5, 40)
                + min(len(words) // 20, 20) + len(present_sections) * 4)
    suggestions = []
    if len(skills) < 5:
        suggestions.append("Add a dedicated skills section with relevant tools and technologies.")
    if "experience" not in present_sections and "projects" not in present_sections:
        suggestions.append("Include experience or project examples that demonstrate your abilities.")
    if "education" not in present_sections:
        suggestions.append("Add an education section with your qualification and graduation date.")
    if len(words) < 180:
        suggestions.append("Add more detail about achievements, responsibilities, and measurable outcomes.")
    if not suggestions:
        suggestions.append("Tailor your achievements and keywords to each role before applying.")
    return {"text": text, "skills": skills, "score": score, "suggestions": suggestions}


def match_score(resume_skills, job_skills, resume_text="", job_description=""):
    """Combine exact skill coverage with lightweight TF-IDF text similarity."""
    job_set = {skill.casefold() for skill in job_skills}
    resume_set = {skill.casefold() for skill in resume_skills}
    coverage = len(job_set & resume_set) / len(job_set) if job_set else 0
    similarity = 0
    if resume_text.strip() and job_description.strip():
        try:
            vectors = TfidfVectorizer(stop_words="english").fit_transform(
                [resume_text, job_description])
            similarity = float(cosine_similarity(vectors[0:1], vectors[1:2])[0][0])
        except ValueError:
            similarity = 0
    return round(100 * (0.8 * coverage + 0.2 * similarity))
