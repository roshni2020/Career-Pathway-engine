# EvidPath — Basic Version Guide

A simple guide for building a basic version of EvidPath: an app that turns a
resume into a career skill-gap analysis and roadmap.

## What It Does (Basic Version)

1. User signs up / logs in.
2. User uploads a resume (PDF) or enters skills manually.
3. User picks a target career role.
4. App shows which required skills the user already has and which are missing.
5. App generates a simple ordered list of skills to learn next.

That's it — no job-market data, no course recommendations, no AI chat assistant
needed for the basic version. Those can be added later.

## Simple Architecture

```
evidpath/
├── api/            # FastAPI app: routes, models, auth, db
│   ├── main.py
│   ├── models.py
│   └── db.py
├── core/           # skill-gap matching logic
├── data/           # roles.json + skills.json (your dataset)
├── frontend/        # React app: upload page, results page
├── requirements.txt
└── .env.example
```

- **api/** — handles auth, file upload, and returns JSON results.
- **core/** — the actual logic: parse resume text → extract skills → compare
  to the chosen role's required skills → return matched/missing skills.
- **data/** — a small JSON file mapping roles to required skills. This is your
  whole "knowledge base" for the basic version.
- **frontend/** — two or three pages: login, upload/select role, results.

## Tech Stack (Basic Version)

- Backend: Python, FastAPI, SQLAlchemy, SQLite
- Auth: JWT email/password
- Resume parsing: a PDF-to-text library + simple keyword matching against
  your skills list (no embeddings needed yet)
- Frontend: React + Tailwind CSS
- Deployment: run locally, or one Vercel (frontend) + one backend host later

## Build Order

1. Set up FastAPI + SQLite + JWT auth (signup/login).
2. Add a `data/roles.json` file with 3–5 roles and their required skills.
3. Add a resume upload endpoint that extracts text from the PDF.
4. Match extracted text against the skills list (simple keyword match).
5. Compare matched skills to the selected role's required skills → return
   "have" vs. "missing".
6. Build the frontend: login page, upload + role-select page, results page.

## The Prompt

```
Build a basic version of EvidPath: an app where a user uploads a resume PDF,
picks a target career role, and sees which required skills they already have
and which are missing.

Keep it simple:

Backend (Python, FastAPI):
- api/ — routes for signup/login (JWT), resume upload, and skill-gap results
- core/ — logic that extracts skills from resume text and compares them to a
  role's required skills using simple keyword matching (no embeddings)
- data/ — a roles.json file with a handful of roles, each with a list of
  required skills
- SQLite database via SQLAlchemy for users and saved results

Frontend (React + Tailwind):
- Login/signup page
- Upload resume + select target role page
- Results page showing "skills you have" vs. "skills you're missing"

Don't add job-market data, course recommendations, or an AI chat assistant —
keep this to the core upload → compare → results flow only.

Start by scaffolding the FastAPI app with auth, then add the roles.json
dataset, then the resume upload + skill matching endpoint, then the frontend
pages. Show me working output at each step before moving to the next.
```
