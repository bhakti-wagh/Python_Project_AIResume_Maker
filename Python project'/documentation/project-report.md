# Project Report: AI Resume and Job Matcher

## Abstract

AI Resume and Job Matcher is a Flask web application that helps job seekers understand the skills present in their resumes and discover relevant job listings. Users create an account, upload a text-based PDF or DOCX, and receive a catalog-based skills extraction, an explainable completeness score, and practical improvement suggestions. Job recommendations combine skill overlap with TF-IDF text similarity. A private, rule-guided career coach uses the saved profile and job data to answer common questions about resume feedback, skill gaps, role matches, and interview preparation without sending data to an external AI service. Users can record applications and follow their status. Administrators can publish or deactivate listings and update application statuses. SQLite provides persistent storage; Werkzeug password hashing and per-form CSRF tokens protect account actions. The project is intended as an educational prototype and its matching scores are decision-support signals, not employment decisions.

## Problem Statement

Students and early-career candidates often have difficulty identifying how their experience maps to job requirements and keeping multiple applications organized. Manual comparison is time-consuming, while generic job boards may not explain skill gaps or provide a simple way to track applications. This project provides an accessible workspace for resume insights, role matching, and application tracking.

## Objectives

1. Provide validated user registration, login, and role-based administrator access.
2. Parse selectable text from PDF and DOCX resumes.
3. Identify skills from a documented vocabulary and produce actionable feedback.
4. Rank jobs using relevant skill overlap and text similarity.
5. Provide job search and filtering, job applications, and status tracking.
6. Enable administrators to manage postings and application statuses.
7. Store user, resume, job, and application data in a relational SQLite database.

## System Requirements

### Minimum software

- Python 3.10 or later (3.11+ recommended)
- pip and a virtual environment
- Windows, macOS, or Linux
- Modern web browser
- Internet access for the optional Google Fonts stylesheet; the application itself works without it

### Runtime/development packages

Flask, pdfplumber, python-docx, and scikit-learn. The exact supported version ranges are in `requirements.txt`.

### Suggested hardware

- 2 CPU cores
- 4 GB RAM
- 100 MB free disk space, plus space for uploaded resumes

## System Architecture

```text
Browser (HTML/CSS/JavaScript)
       │ HTTP forms and pages
       ▼
Flask application and route blueprints
  ├─ Account/session and CSRF security
  ├─ Resume parser → analyzer and job matcher
  ├─ Job search, applications, and admin actions
  └─ Database models and validation
       │
       ├──────── SQLite (users, resumes, jobs, applications)
       └──────── Private uploads directory (PDF/DOCX)
```

## Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ RESUMES : owns
    USERS ||--o{ APPLICATIONS : submits
    JOBS ||--o{ APPLICATIONS : receives
    RESUMES o|--o{ APPLICATIONS : attached_to
    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        datetime created_at
    }
    RESUMES {
        int id PK
        int user_id FK
        string original_filename
        string stored_filename UK
        text extracted_text
        json skills_json
        int score
        json suggestions_json
        datetime created_at
    }
    JOBS {
        int id PK
        string title
        string company
        string location
        string job_type
        text description
        json skills_json
        boolean is_active
        datetime posted_at
    }
    APPLICATIONS {
        int id PK
        int user_id FK
        int job_id FK
        int resume_id FK
        string status
        datetime applied_at
    }
```

## Data Flow Diagram

### Context

```mermaid
flowchart LR
    Candidate[Candidate] -->|account, resume, search, application| System((AI Resume and Job Matcher))
    System -->|analysis, matches, tracker| Candidate
    Administrator[Administrator] -->|job postings, status updates| System
    System -->|listing and application overview| Administrator
    System <--> Database[(SQLite database)]
    System <--> Files[(Private resume uploads)]
```

### Resume-analysis level

```mermaid
flowchart TD
    User[Candidate uploads PDF or DOCX] --> Validate[Validate extension and size]
    Validate --> Parse[Extract selectable document text]
    Parse --> Skills[Detect known skills]
    Skills --> Score[Calculate completeness score and suggestions]
    Score --> Save[(Save resume analysis in SQLite)]
    Save --> Match[Compare skills and text with active jobs]
    Match --> Results[Dashboard recommendations and missing skills]
```

## Database Schema

The canonical executable schema is [app/schema.sql](../app/schema.sql).

| Table | Purpose | Important constraints |
|---|---|---|
| `users` | Candidate and admin accounts | Unique case-insensitive email; role limited to `user`/`admin` |
| `resumes` | Parsed resume content and analysis | User foreign key; score 0–100; random stored filename |
| `jobs` | Active/inactive job postings and required skills | `is_active` boolean; skills serialized as JSON |
| `applications` | Candidate/job application and workflow state | Unique user/job pair; status constrained to four values |

Foreign keys cascade when a user or job is removed. Deleting a resume sets an attached application’s `resume_id` to null. Indexes support user resume history, active job search ordering, and the application tracker.

## Installation and Operation

See the step-by-step [README](../README.md). In brief:

1. Create/activate a virtual environment and install `requirements.txt`.
2. Set `SECRET_KEY` to a long random value.
3. Run `python -m flask --app run.py init-db --seed`.
4. Start with `python run.py`.
5. Register a user; create an administrator with `python -m flask --app run.py create-admin`.

## Test Cases

| ID | Test | Expected result |
|---|---|---|
| TC-01 | Register with valid details | Account created; user reaches dashboard |
| TC-02 | Register using duplicate email (case-insensitive) | Validation error; duplicate account is not created |
| TC-03 | Sign in with incorrect credentials | Generic error; no session is created |
| TC-04 | Open dashboard without sign-in | Redirected to sign-in |
| TC-05 | Search jobs by title/keyword and location | Only matching active postings are shown |
| TC-06 | Upload a valid DOCX resume | Text extracted, skills scored, detail page shown |
| TC-07 | Upload unsupported or unreadable resume | Helpful error; invalid upload is not retained |
| TC-08 | Submit an application twice for one role | First application is tracked; second is rejected as duplicate |
| TC-09 | Candidate requests another user’s resume | Not found response |
| TC-10 | Submit a form with invalid CSRF token | Request rejected with HTTP 400 |
| TC-11 | Admin posts/deactivates a job | Job appears in search, then is removed from public listings |
| TC-12 | Admin changes application status | New status is persisted and displayed |

Run executable tests with `python -m unittest discover -s tests -v`.

## Limitations and Future Scope

- Expand the curated skills vocabulary, support synonyms, and allow administrators to tailor job taxonomies.
- Add OCR as an opt-in service for scanned documents and provide clear privacy/retention controls.
- Improve matching with evaluated, bias-audited ranking and explainable per-skill match reasons.
- Add pagination, email notifications, password reset, and account profile settings.
- Add audit logging, deployment hardening, malware scanning, rate limits, and automated database backups.
- Support employer accounts and a richer application pipeline.
- Add localization and accessible language/keyboard testing.

## Ethical and Privacy Notes

The score and ranking are heuristic and can miss skills or reflect limitations in the vocabulary. They must not be used as an automated hiring decision. Resume text may contain sensitive personal information; deploy only with appropriate access controls, retention policy, encrypted storage, and explicit user consent.
