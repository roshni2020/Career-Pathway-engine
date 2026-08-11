# ── api/main.py ────────────────────────────────────────────────────────────
# FastAPI backend — wires all layers together into REST endpoints.
# ──────────────────────────────────────────────────────────────────────────

import os
import re
import sys
import json
import time
import logging
import ipaddress
from collections import defaultdict, deque
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("career_helper")

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from jwt import InvalidTokenError

from core.engine import (
    compare_roles, get_role_overview, hidden_roles, skill_roi, list_all_roles,
    combine_evidence_scores, calculate_project_evidence_score,
)
from roadmap.roadmap_engine import build_roadmap
from core.custom_roles_engine import (
    smart_skill_gap, get_custom_role_overview,
    list_all_roles_combined, is_custom_role,
    list_custom_roles, custom_roadmap, custom_skill_roi
)
from ragx.rag_explainer import (
    app_help_reply, career_fallback_reply, immediate_career_reply, explain_skill_gap,
    explain_roadmap, explain_courses, chat_reply,
)
from ragx.retriever import CareerRetriever, public_sources
from core.anthropic_client import get_api_key as _get_api_key
from recommender.course_recommender import get_courses_for_skills, _get_api_key as _get_yt_key
from parser.resume_parser import parse_resume_from_bytes, parse_project_descriptions
from mapper.skill_mapper import SkillMapper
from core.role_family_predictor import predict_role_family
from market.job_market import get_job_count, get_demand_for_skills, get_job_listings
import requests as _requests

from api.db import (
    init_db, get_db, create_user, authenticate_user,
    create_token, decode_token, save_analysis,
    get_user_analyses,
    get_user_by_id, get_checklist, upsert_checklist_item,
    delete_checklist_item, get_checklist_progress,
    get_latest_profile_with_role, save_skill_profile_with_role,
    get_or_create_google_user, save_feedback, create_password_reset, use_password_reset
)
from api.models import (
    RegisterRequest, LoginRequest, AuthResponse, ForgotPasswordRequest, ResetPasswordRequest,
    SkillGapRequest, CompareRequest, RoleOverviewRequest,
    CoursesRequest, RoadmapRequest, SaveAnalysisRequest, RoleFamilyRequest
)
from pydantic import BaseModel as PydanticBase
from typing import Optional

# ── App setup ──────────────────────────────────────────────────────────────
app = FastAPI(
    title       = "Career Pathway Intelligence API",
    description = "Skill gap analysis, career roadmaps, and course recommendations",
    version     = "1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins     = [
        "http://localhost:3000", "http://localhost:5173",
        "https://evidpath.vercel.app",
        "https://evidpath.com", "https://www.evidpath.com",
    ],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Init on startup ────────────────────────────────────────────────────────
print("Initialising database...")
init_db()

print("Loading skill mapper (BERT model)...")
skill_mapper = SkillMapper()
career_retriever = CareerRetriever(skill_mapper.model)
print("All systems ready")

# ── Explanation cache ──────────────────────────────────────────────────────
# api_key deliberately isn't a parameter here — it's a process-wide secret,
# not something that should vary the cache key or sit in cached-function
# memory as an argument value.
@lru_cache(maxsize=256)
def _cached_skill_gap_explanation(skills_key, target_role, user_name):
    result = smart_skill_gap(list(skills_key), target_role, mapper=skill_mapper)
    query = f"{target_role}: why these skills matter: {', '.join(result['missing_skills'][:8])}"
    evidence = career_retriever.retrieve(query)
    explanation = explain_skill_gap(
        result, user_name=user_name, api_key=_get_api_key(), evidence=evidence
    )
    return explanation, public_sources(evidence)


# ── Auth helper ────────────────────────────────────────────────────────────
def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ")[1]
    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
        user    = get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")


def get_current_user_optional(authorization: str = Header(None), db: Session = Depends(get_db)):
    """Like get_current_user, but returns None instead of 401 for guests."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        return get_current_user(authorization, db)
    except HTTPException:
        return None


def _require_owner(current_user, user_id: int):
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized for this user")


# ── Rate limiting ──────────────────────────────────────────────────────────
# Guards endpoints that can trigger paid third-party API calls (Claude,
# YouTube) — without this, an unauthenticated caller could hit them in a
# tight loop and run up the API bill. Per-IP fixed window, in memory.
# ponytail: single-process in-memory limiter, resets on restart and doesn't
# share state across instances — move to a Redis-backed limiter if this ever
# runs behind more than one worker/instance.
_RATE_LIMIT_WINDOW_S = 60
_RATE_LIMIT_MAX_REQUESTS = 20
_rate_limit_hits = defaultdict(deque)


def _client_ip(request: Request):
    """Use proxy headers only when the deployment explicitly trusts its proxy."""
    if os.environ.get("TRUST_PROXY_HEADERS", "").lower() in {"1", "true", "yes"}:
        forwarded = request.headers.get("x-forwarded-for", "").split(",", 1)[0].strip()
        try:
            return str(ipaddress.ip_address(forwarded))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(request, bucket, max_requests, window_s):
    now = time.monotonic()
    hits = _rate_limit_hits[(bucket, _client_ip(request))]
    while hits and now - hits[0] > window_s:
        hits.popleft()
    if len(hits) >= max_requests:
        raise HTTPException(status_code=429, detail="Too many requests — please slow down")
    hits.append(now)

def rate_limit(request: Request):
    _enforce_rate_limit(request, "paid", _RATE_LIMIT_MAX_REQUESTS, _RATE_LIMIT_WINDOW_S)


def auth_rate_limit(request: Request):
    path = request.scope.get("path", "auth")
    _enforce_rate_limit(request, f"auth:{path}", 10, 300)


# ── Health check ───────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"status": "running", "message": "Career Pathway Intelligence API", "docs": "/docs"}


# ── Roles ──────────────────────────────────────────────────────────────────
@app.get("/api/roles")
def get_roles():
    return {
        "roles":        list_all_roles_combined(),
        "custom_roles": list_custom_roles(),
        "onet_roles":   list_all_roles()
    }


# ── Auth ───────────────────────────────────────────────────────────────────
@app.post("/api/register", response_model=AuthResponse)
def register(request: RegisterRequest, db: Session = Depends(get_db), _rl=Depends(auth_rate_limit)):
    user = create_user(db, request.email, request.name, request.password)
    if not user:
        raise HTTPException(status_code=400, detail="Email already registered")
    token = create_token(user.id, user.email)
    _send_email(user.email, "Welcome to EvidPath", "Thank you for trying EvidPath. Your account is ready.")
    return AuthResponse(token=token, user_id=user.id, name=user.name, email=user.email)


@app.post("/api/login", response_model=AuthResponse)
def login(request: LoginRequest, db: Session = Depends(get_db), _rl=Depends(auth_rate_limit)):
    user = authenticate_user(db, request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_token(user.id, user.email)
    return AuthResponse(token=token, user_id=user.id, name=user.name, email=user.email)


GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")

class GoogleLoginRequest(PydanticBase):
    credential: str  # the ID token from Google Identity Services


@app.post("/api/auth/google", response_model=AuthResponse)
def google_login(request: GoogleLoginRequest, db: Session = Depends(get_db), _rl=Depends(auth_rate_limit)):
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Google login is not configured")

    from google.oauth2 import id_token as google_id_token
    from google.auth.transport import requests as google_requests

    try:
        payload = google_id_token.verify_oauth2_token(
            request.credential, google_requests.Request(), GOOGLE_CLIENT_ID
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Google could not verify this credential. Check that the production domain is an authorized JavaScript origin and that frontend/backend client IDs match.",
        )

    user = get_or_create_google_user(db, payload["email"], payload.get("name", payload["email"]))
    token = create_token(user.id, user.email)
    return AuthResponse(token=token, user_id=user.id, name=user.name, email=user.email)


@app.post("/api/forgot-password")
def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db), _rl=Depends(auth_rate_limit)):
    token = create_password_reset(db, request.email)
    if token:
        app_url = os.environ.get("FRONTEND_URL", "https://evidpath.com").rstrip("/")
        _send_email(
            request.email,
            "Reset your EvidPath password",
            f"Reset your password within 30 minutes: {app_url}/reset-password?token={token}",
        )
    return {"reset_requested": True}


@app.post("/api/reset-password")
def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db), _rl=Depends(auth_rate_limit)):
    if not use_password_reset(db, request.token, request.password):
        raise HTTPException(status_code=400, detail="This reset link is invalid or expired")
    return {"password_reset": True}


def _send_email(to, subject, text):
    api_key = os.environ.get("RESEND_API_KEY")
    from_email = os.environ.get("EMAIL_FROM")
    if not api_key or not from_email:
        return False
    try:
        response = _requests.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {api_key}"},
            json={"from": from_email, "to": [to], "subject": subject, "text": text},
            timeout=15,
        )
        response.raise_for_status()
        return True
    except _requests.RequestException:
        logger.exception("Email delivery failed")
        return False


class FeedbackRequest(PydanticBase):
    message: str
    rating: Optional[int] = None


@app.post("/api/feedback")
def feedback(request: FeedbackRequest, db: Session = Depends(get_db),
             current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    message = request.message.strip()
    if not message or len(message) > 3000:
        raise HTTPException(status_code=400, detail="Feedback must be between 1 and 3,000 characters")
    if request.rating is not None and not 1 <= request.rating <= 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    item = save_feedback(db, current_user.id, message, request.rating)
    owner = os.environ.get("OWNER_EMAIL")
    body = f"From: {current_user.name} <{current_user.email}>\nRating: {request.rating or 'not provided'}\n\n{message}"
    email_sent = bool(owner and _send_email(owner, "EvidPath feedback", body))
    return {"feedback_received": True, "feedback_id": item.id, "email_sent": email_sent}


# ── Core analysis ──────────────────────────────────────────────────────────
@app.post("/api/skill-gap")
def skill_gap(request: SkillGapRequest, db: Session = Depends(get_db),
              current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    result = smart_skill_gap(request.skills, request.target_role, mapper=skill_mapper)
    if not result or "message" in result:
        raise HTTPException(status_code=404, detail=result.get("message", "Role not found"))

    explanation, sources = None, []
    if request.explain:
        try:
            _get_api_key()  # raise early if not configured, before hitting the cache
            skills_key  = tuple(sorted(request.skills))
            explanation, sources = _cached_skill_gap_explanation(
                skills_key, request.target_role, request.user_name
            )
        except Exception:
            explanation = None

    latest = get_latest_profile_with_role(db, current_user.id)
    requested = {s.strip().lower() for s in request.skills if s.strip()}
    saved = {s.strip().lower() for s in latest.get("skills", []) if s.strip()}
    same_profile = bool(saved) and requested == saved
    save_skill_profile_with_role(
        db, current_user.id, request.skills, request.target_role,
        source=latest.get("source") if same_profile else "manual",
        resume_filename=latest.get("resume_filename") if same_profile else None,
        metadata={
            "education": latest.get("education", []),
            "education_level": latest.get("education_level"),
            "years_experience": latest.get("years_experience"),
            "seniority_level": latest.get("seniority_level"),
        } if same_profile else None,
    )
    return {**result, "explanation": explanation, "sources": sources}


@app.post("/api/roadmap")
def roadmap(request: RoadmapRequest, current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    target = request.target_role

    if is_custom_role(target):
        result = custom_roadmap(request.skills, target, n_steps=request.n_steps)
    else:
        result = build_roadmap(request.skills, target, n_steps=request.n_steps, mapper=skill_mapper)

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    narrative = None
    if request.explain:
        try:
            ant_key   = _get_api_key()
            narrative = explain_roadmap(result, api_key=ant_key)
        except Exception:
            narrative = None

    return {**result, "narrative": narrative, "display_role": request.target_role}


@app.post("/api/courses")
def courses(request: CoursesRequest, current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    try:
        yt_key           = _get_yt_key()
        courses_by_skill = get_courses_for_skills(
            request.skills, api_key=yt_key, max_per_skill=request.max_per_skill
        )
    except ValueError:
        logger.exception("Course lookup failed")
        raise HTTPException(status_code=500, detail="Course lookup failed")

    explanations = None
    if request.explain:
        try:
            ant_key      = _get_api_key()
            explanations = {}
            for skill, skill_courses in courses_by_skill.items():
                explanations[skill] = explain_courses(
                    skill, skill_courses,
                    gap_context=request.target_role, api_key=ant_key
                )
        except Exception:
            explanations = None

    return {"courses_by_skill": courses_by_skill, "explanations": explanations}


@app.post("/api/compare")
def compare(request: CompareRequest):
    result = compare_roles(request.role1, request.role2)
    if "message" in result:
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@app.post("/api/overview")
def overview(request: RoleOverviewRequest):
    if is_custom_role(request.role_name):
        return get_custom_role_overview(request.role_name)
    return get_role_overview(request.role_name)


@app.post("/api/hidden-roles")
def discover(request: SkillGapRequest):
    mapped_skills = skill_mapper.map_skills(request.skills)["mapped_skills"]
    results = hidden_roles(mapped_skills, top_n=8, min_overlap=2)

    # hidden_roles() only ranks candidates — it scores them with its own discovery
    # heuristic (geometric mean of role/user coverage over mapped skill categories),
    # which is a different number from what /api/skill-gap ("Analyse") computes for
    # the same role even when it's not a custom role, since that uses a plain
    # matched/total ratio. Rescore every candidate with smart_skill_gap — the exact
    # function /api/skill-gap calls — so the % shown here always matches what
    # clicking "Analyse" on that role displays next, for every role, not just ones
    # that happen to also be custom roles.
    for r in results:
        gap = smart_skill_gap(request.skills, r["role"], mapper=skill_mapper)
        if gap and "message" not in gap:
            r["score"]                = gap["match_score"]
            r["matched_skills_count"] = len(gap["matched_skills"])
            r["role_total_skills"]    = len(gap["matched_skills"]) + len(gap["missing_skills"])
    results.sort(key=lambda r: r["score"], reverse=True)

    return {"roles": results}


@app.post("/api/predict-role-family")
def predict_role_family_endpoint(request: RoleFamilyRequest):
    mapped_skills = skill_mapper.map_skills(request.skills)["mapped_skills"]
    return predict_role_family(mapped_skills)


@app.post("/api/skill-roi")
def skill_roi_endpoint(request: SkillGapRequest):
    if is_custom_role(request.target_role):
        result = custom_skill_roi(request.skills, request.target_role)
    else:
        result = skill_roi(request.skills, request.target_role)
    if "message" in result:
        raise HTTPException(status_code=404, detail=result["message"])
    return result


# ── Live job-market data ──────────────────────────────────────────────────
class JobDemandRequest(PydanticBase):
    target_role: str
    skills:      Optional[list[str]] = None
    country:     str = "us"


@app.post("/api/job-demand")
def job_demand(request: JobDemandRequest):
    try:
        role_postings = get_job_count(request.target_role, country=request.country)
    except ValueError:
        logger.exception("Job-demand role lookup failed")
        raise HTTPException(status_code=500, detail="Job-demand lookup failed")
    except _requests.RequestException:
        logger.exception("Adzuna request failed")
        raise HTTPException(status_code=502, detail="Adzuna request failed")

    try:
        skill_demand = (
            get_demand_for_skills(request.skills, country=request.country)
            if request.skills else None
        )
    except (ValueError, _requests.RequestException):
        logger.exception("Job-demand skill lookup failed")
        skill_demand = None

    return {
        "target_role":   request.target_role,
        "live_postings": role_postings,
        "skill_demand":  skill_demand,
    }


# Curated fallback — always worth checking regardless of what Adzuna returns.
JOB_SEARCH_SITES = [
    {"name": "LinkedIn Jobs", "url": "https://www.linkedin.com/jobs/"},
    {"name": "Indeed",        "url": "https://www.indeed.com/"},
    {"name": "Glassdoor",     "url": "https://www.glassdoor.com/Job/index.htm"},
    {"name": "Wellfound (startups)", "url": "https://wellfound.com/jobs"},
    {"name": "Built In (tech)", "url": "https://builtin.com/jobs"},
]


class JobPostingsRequest(PydanticBase):
    target_role: str
    location:    Optional[str] = None
    country:     str = "us"


@app.post("/api/job-postings")
def job_postings(request: JobPostingsRequest, current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    try:
        listings = get_job_listings(
            request.target_role, country=request.country, location=request.location
        )
    except ValueError:
        logger.exception("Job listing lookup failed")
        raise HTTPException(status_code=500, detail="Job listing lookup failed")
    except _requests.RequestException:
        logger.exception("Adzuna request failed")
        raise HTTPException(status_code=502, detail="Adzuna request failed")

    return {
        "target_role":  request.target_role,
        "listings":     listings,
        "search_sites": JOB_SEARCH_SITES,
    }


# ── Chatbot ────────────────────────────────────────────────────────────────
# In-memory session history: {session_id: [{"role": "user"|"bot", "text": str}, ...]}
_chat_sessions = {}

class ChatRequest(PydanticBase):
    message:    str
    session_id: str
    user_name:  Optional[str] = None

class ChatResetRequest(PydanticBase):
    session_id: str


_ROLE_MATCH_STOPWORDS = {
    "the", "a", "an", "role", "job", "position", "career", "path",
    "for", "of", "in", "to", "and", "or", "is", "am", "my", "at", "on",
}

def _normalize_word(word):
    """Crude singular/plural fold — 'developers' -> 'developer' — so O*NET's
    pluralised role names ('Software Developers') still match casual singular
    phrasing ('software developer')."""
    return word[:-1] if len(word) > 4 and word.endswith("s") else word

def _role_words(text):
    return {
        _normalize_word(w) for w in re.findall(r"[a-z0-9]+", text.lower())
        if w not in _ROLE_MATCH_STOPWORDS
    }

def _detect_role_in_message(message):
    """
    Find the role most likely being asked about in a chat message.
    Tries an exact name match first (cheap, most reliable), then falls back
    to word-overlap scoring so loose phrasing ("the AI role", "ML eng",
    "software developer") still resolves to the right role.
    """
    msg_lower = message.lower()
    all_roles = list_all_roles_combined()

    exact = [r for r in all_roles if r.lower() in msg_lower]
    if exact:
        return max(exact, key=len)

    msg_words = _role_words(message)
    if not msg_words:
        return None

    best_role, best_score = None, 0.0
    for role in all_roles:
        role_words = _role_words(role)
        if not role_words:
            continue
        overlap = len(role_words & msg_words)
        if overlap == 0:
            continue
        score = overlap / len(role_words)
        if score > best_score:
            best_score, best_role = score, role

    return best_role if best_score >= 0.5 else None


@app.post("/api/chat")
def chat(request: ChatRequest, db: Session = Depends(get_db),
         current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    # History is keyed by the verified auth identity, never by the
    # client-supplied session_id — otherwise an authenticated attacker could
    # pass another user's id as session_id and read/pollute their chat
    # history (IDOR).
    session_key = f"user:{current_user.id}"
    history = _chat_sessions.setdefault(session_key, [])
    help_reply = app_help_reply(request.message)
    if help_reply:
        history.append({"role": "user", "text": request.message})
        history.append({"role": "bot", "text": help_reply})
        return {"response": help_reply, "sources": [], "degraded": False}

    # Ground the reply in the user's saved profile, when there is one.
    # Identity comes from the verified auth token, never from the
    # client-supplied session_id — otherwise anyone could read another
    # user's saved skills by guessing their session_id/user_id.
    profile_context = None
    if current_user is not None:
        profile = get_latest_profile_with_role(db, current_user.id)
        if profile.get("skills"):
            profile_context = {"skills": profile["skills"]}
            detected_role = _detect_role_in_message(request.message)
            if detected_role:
                gap = smart_skill_gap(profile["skills"], detected_role, mapper=skill_mapper)
                if gap and "message" not in gap:
                    profile_context["gap"] = {
                        "target_role":    detected_role,
                        "match_score":    gap["match_score"],
                        "matched_skills": gap["matched_skills"][:8],
                        "missing_skills": [s["Skill"] for s in gap["recommended_next_skills"][:5]],
                    }

    immediate_reply = immediate_career_reply(request.message, profile_context)
    if immediate_reply:
        history.append({"role": "user", "text": request.message})
        history.append({"role": "bot", "text": immediate_reply})
        return {"response": immediate_reply, "sources": [], "degraded": False}

    try:
        ant_key = _get_api_key()
        evidence = career_retriever.retrieve(request.message)
        reply   = chat_reply(
            request.message, history=history,
            user_name=request.user_name, api_key=ant_key,
            profile_context=profile_context, evidence=evidence
        )
    except Exception as exc:
        logger.exception("Chat failed")
        return {
            "response": career_fallback_reply(profile_context),
            "sources": [],
            "degraded": True,
            "error": type(exc).__name__,
        }

    history.append({"role": "user", "text": request.message})
    history.append({"role": "bot", "text": reply})

    return {"response": reply, "sources": public_sources(evidence)}


@app.post("/api/chat/reset")
def chat_reset(request: ChatResetRequest, current_user=Depends(get_current_user)):
    # Requires auth and only ever clears the caller's own history — previously
    # this was unauthenticated and let anyone wipe any user's session by
    # guessing session_id.
    _chat_sessions.pop(f"user:{current_user.id}", None)
    return {"reset": True}


# ── Resume upload ──────────────────────────────────────────────────────────
MAX_RESUME_BYTES = 10 * 1024 * 1024  # 10 MB


class ProjectAnalysisRequest(PydanticBase):
    resume_skills: list[str]
    target_role: str
    project_descriptions: str


@app.post("/api/analyze-projects")
def analyze_projects(request: ProjectAnalysisRequest, current_user=Depends(get_current_user),
                     _rl=Depends(rate_limit)):
    try:
        projects = parse_project_descriptions(request.project_descriptions, _get_api_key())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        logger.exception("Project analysis failed")
        raise HTTPException(status_code=502, detail="Project analysis failed")
    combined = list(dict.fromkeys(request.resume_skills + projects["skills"]))
    skill_gap = smart_skill_gap(request.resume_skills, request.target_role, mapper=skill_mapper)
    if not skill_gap or "message" in skill_gap:
        raise HTTPException(status_code=404, detail=f"Role '{request.target_role}' not found")
    skill_score = skill_gap["match_score"]
    project_score, evidence_dimensions = calculate_project_evidence_score(projects["skills"])
    return {
        "resume_skills": request.resume_skills,
        "project_skills": projects["skills"],
        "combined_skills": combined,
        "evidence": projects["evidence"],
        "skill_gap_score": skill_score,
        "project_evidence_score": project_score,
        "project_evidence_dimensions": evidence_dimensions,
        "combined_score": combine_evidence_scores(skill_score, project_score),
        "formula": "60% skill coverage + 40% project evidence",
        "skill_gap_result": skill_gap,
    }

@app.post("/api/upload-resume")
async def upload_resume(file: UploadFile = File(...), target_role: Optional[str] = Form(None),
                        db: Session = Depends(get_db),
                        current_user=Depends(get_current_user), _rl=Depends(rate_limit)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    pdf_bytes = await file.read(MAX_RESUME_BYTES + 1)
    if len(pdf_bytes) > MAX_RESUME_BYTES:
        raise HTTPException(status_code=413, detail="Resume file too large (10MB max)")

    try:
        ant_key      = _get_api_key()
        parse_result = parse_resume_from_bytes(pdf_bytes, api_key=ant_key)
    except ValueError:
        logger.exception("Resume text extraction failed")
        raise HTTPException(status_code=400, detail="No readable text was found in this PDF")
    except (PermissionError, RuntimeError, _requests.RequestException):
        logger.exception("Resume AI extraction failed")
        raise HTTPException(status_code=502, detail="Resume AI extraction is temporarily unavailable")
    except Exception:
        logger.exception("Resume parsing failed")
        raise HTTPException(status_code=500, detail="Resume parsing failed")

    try:
        map_result = skill_mapper.map_resume_skills(parse_result["skills"])
    except Exception:
        logger.exception("Skill mapping failed")
        raise HTTPException(status_code=500, detail="Skill mapping failed")

    # Persist to the user's profile so it's there next time — resume upload,
    # skill gap, and the chatbot all read from the same saved profile instead
    # of needing the resume re-parsed every session. Identity comes from the
    # verified auth token; a client-supplied user_id would let anyone
    # overwrite someone else's profile.
    save_skill_profile_with_role(
        db, current_user.id, parse_result["skills"], target_role=target_role,
        source="resume_upload", resume_filename=os.path.basename(file.filename),
        metadata={
            "education": parse_result.get("education", []),
            "education_level": parse_result.get("education_level"),
            "years_experience": parse_result.get("years_experience"),
            "seniority_level": parse_result.get("seniority_level"),
        },
    )

    return {
        **parse_result,
        "mapped_skills":    map_result["mapped_skills"],
        "mapping_coverage": map_result["coverage"],
        "skill_mappings":   map_result["mappings"]
    }


# ── User data ──────────────────────────────────────────────────────────────
# Every endpoint below reads or writes data scoped to a specific user_id, so
# each requires a valid auth token whose identity matches that user_id —
# otherwise any caller could read or overwrite another user's data.
@app.post("/api/save")
def save(request: SaveAnalysisRequest, db: Session = Depends(get_db),
         current_user=Depends(get_current_user)):
    _require_owner(current_user, request.user_id)
    analysis = save_analysis(
        db,
        user_id     = request.user_id,
        target_role = request.target_role,
        skills      = request.skills,
        match_score = request.match_score,
        result      = request.result_json
    )
    return {"saved": True, "id": analysis.id}


@app.get("/api/history/{user_id}")
def history(user_id: int, db: Session = Depends(get_db),
           current_user=Depends(get_current_user)):
    _require_owner(current_user, user_id)
    analyses = get_user_analyses(db, user_id, limit=20)
    return {
        "analyses": [
            {
                "id":          a.id,
                "target_role": a.target_role,
                "match_score": a.match_score,
                "skills":      json.loads(a.skills_json),
                "created_at":  a.created_at.isoformat()
            }
            for a in analyses
        ]
    }


@app.get("/api/profile/{user_id}")
def get_profile(user_id: int, db: Session = Depends(get_db),
                current_user=Depends(get_current_user)):
    _require_owner(current_user, user_id)
    profile = get_latest_profile_with_role(db, user_id)
    return profile


# ── Checklist endpoints ────────────────────────────────────────────────────

class ChecklistItemRequest(PydanticBase):
    user_id:     int
    skill:       str
    target_role: str
    completed:   bool

class ChecklistBulkRequest(PydanticBase):
    user_id:     int
    target_role: str
    skills:      list[str]


@app.get("/api/checklist/{user_id}")
def get_user_checklist(user_id: int, target_role: str = None,
                       db: Session = Depends(get_db),
                       current_user=Depends(get_current_user)):
    _require_owner(current_user, user_id)
    items    = get_checklist(db, user_id, target_role)
    progress = get_checklist_progress(db, user_id, target_role) if target_role else 0
    return {
        "items": [
            {
                "skill":       i.skill,
                "target_role": i.target_role,
                "completed":   i.completed,
                "updated_at":  i.updated_at.isoformat()
            }
            for i in items
        ],
        "progress": progress,
        "total":    len(items),
        "completed": sum(1 for i in items if i.completed)
    }


@app.post("/api/checklist")
def update_checklist_item(request: ChecklistItemRequest,
                          db: Session = Depends(get_db),
                          current_user=Depends(get_current_user)):
    _require_owner(current_user, request.user_id)
    item = upsert_checklist_item(
        db,
        user_id     = request.user_id,
        skill       = request.skill,
        target_role = request.target_role,
        completed   = request.completed
    )
    return {"saved": True, "skill": item.skill, "completed": item.completed}


@app.post("/api/checklist/bulk")
def init_checklist(request: ChecklistBulkRequest,
                   db: Session = Depends(get_db),
                   current_user=Depends(get_current_user)):
    _require_owner(current_user, request.user_id)
    existing = {i.skill for i in get_checklist(db, request.user_id, request.target_role)}
    added = 0
    for skill in request.skills:
        if skill not in existing:
            upsert_checklist_item(
                db,
                user_id     = request.user_id,
                skill       = skill,
                target_role = request.target_role,
                completed   = False
            )
            added += 1
    progress = get_checklist_progress(db, request.user_id, request.target_role)
    return {"added": added, "progress": progress}


@app.delete("/api/checklist/{user_id}/{target_role}/{skill}")
def remove_checklist_item(user_id: int, target_role: str, skill: str,
                          db: Session = Depends(get_db),
                          current_user=Depends(get_current_user)):
    _require_owner(current_user, user_id)
    delete_checklist_item(db, user_id, skill, target_role)
    return {"deleted": True}
