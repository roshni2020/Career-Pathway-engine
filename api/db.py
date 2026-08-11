# ── api/db.py ──────────────────────────────────────────────────────────────
# Database setup + user auth using SQLAlchemy.
# Defaults to local SQLite; set DATABASE_URL (e.g. in .env) to point at
# Postgres or any other SQLAlchemy-supported database instead.
# ──────────────────────────────────────────────────────────────────────────

import os
import json
import hashlib
import secrets
import warnings
from urllib.parse import quote, unquote
from datetime import datetime, timedelta

from sqlalchemy import (
    create_engine, Column, Integer, String,
    Float, Text, DateTime, ForeignKey, Boolean
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

from passlib.context import CryptContext
from jose import JWTError, jwt

# ── Config ─────────────────────────────────────────────────────────────────
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./data/career_helper.db")

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    # No hard-coded fallback — that would let anyone forge tokens. A random
    # per-process key at least keeps forgery impossible, at the cost of
    # invalidating tokens on restart. Set SECRET_KEY in .env to avoid that.
    warnings.warn(
        "SECRET_KEY not set in environment — using a random per-process key "
        "(all logins will be invalidated on restart). Set SECRET_KEY in .env "
        "for production.",
        stacklevel=1,
    )
    SECRET_KEY = secrets.token_hex(32)

ALGORITHM          = "HS256"
TOKEN_EXPIRE_HOURS = 24 * 7

# ── Setup ──────────────────────────────────────────────────────────────────
# check_same_thread only applies to SQLite — Postgres (and other real
# client-server DBs) don't need or accept it.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine       = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base         = declarative_base()
pwd_context  = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Models ─────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String, unique=True, index=True, nullable=False)
    name          = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at    = Column(DateTime, default=datetime.utcnow)
    is_active     = Column(Boolean, default=True)
    analyses      = relationship("Analysis", back_populates="user")
    profiles      = relationship("SkillProfile", back_populates="user")


class Analysis(Base):
    __tablename__ = "analyses"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_role = Column(String, nullable=False)
    skills_json = Column(Text, nullable=False)
    match_score = Column(Float, nullable=False)
    result_json = Column(Text, nullable=False)
    created_at  = Column(DateTime, default=datetime.utcnow)
    user        = relationship("User", back_populates="analyses")


class SkillProfile(Base):
    __tablename__ = "skill_profiles"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    skills_json = Column(Text, nullable=False)
    source      = Column(String, default="manual")
    created_at  = Column(DateTime, default=datetime.utcnow)
    user        = relationship("User", back_populates="profiles")


class ChecklistItem(Base):
    __tablename__ = "checklist_items"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    skill       = Column(String, nullable=False)
    target_role = Column(String, nullable=False)
    completed   = Column(Boolean, default=False)
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow)
    user        = relationship("User", backref="checklist_items")


class Feedback(Base):
    __tablename__ = "feedback"
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    message    = Column(Text, nullable=False)
    rating     = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String, unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used       = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# ── DB init ────────────────────────────────────────────────────────────────

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Password ───────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── JWT ────────────────────────────────────────────────────────────────────

def create_token(user_id: int, email: str) -> str:
    expire  = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS)
    payload = {"sub": str(user_id), "email": email, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


# ── User CRUD ──────────────────────────────────────────────────────────────

def create_user(db, email: str, name: str, password: str):
    if db.query(User).filter(User.email == email).first():
        return None
    user = User(email=email, name=name, password_hash=hash_password(password))
    db.add(user); db.commit(); db.refresh(user)
    return user

def get_user_by_email(db, email: str):
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db, user_id: int):
    return db.query(User).filter(User.id == user_id).first()


def save_feedback(db, user_id: int, message: str, rating=None):
    item = Feedback(user_id=user_id, message=message, rating=rating)
    db.add(item); db.commit(); db.refresh(item)
    return item

def authenticate_user(db, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


def get_or_create_google_user(db, email: str, name: str):
    """Google-authenticated users never set a password — they get a random,
    unusable one so the column stays NOT NULL and email/password login for
    that address simply never succeeds."""
    user = get_user_by_email(db, email)
    if user:
        return user
    return create_user(db, email, name, password=secrets.token_hex(32))


def create_password_reset(db, email: str):
    user = get_user_by_email(db, email)
    if not user:
        return None
    token = secrets.token_urlsafe(32)
    item = PasswordResetToken(
        user_id=user.id,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        expires_at=datetime.utcnow() + timedelta(minutes=30),
    )
    db.add(item); db.commit()
    return token


def use_password_reset(db, token: str, new_password: str):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    item = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used.is_(False),
        PasswordResetToken.expires_at > datetime.utcnow(),
    ).first()
    if not item:
        return False
    user = get_user_by_id(db, item.user_id)
    user.password_hash = hash_password(new_password)
    item.used = True
    db.commit()
    return True


# ── Analysis CRUD ──────────────────────────────────────────────────────────

def save_analysis(db, user_id: int, target_role: str,
                  skills: list, match_score: float, result: dict):
    a = Analysis(
        user_id=user_id, target_role=target_role,
        skills_json=json.dumps(skills), match_score=match_score,
        result_json=json.dumps(result)
    )
    db.add(a); db.commit(); db.refresh(a)
    return a

def get_user_analyses(db, user_id: int, limit: int = 20):
    return (
        db.query(Analysis)
        .filter(Analysis.user_id == user_id)
        .order_by(Analysis.created_at.desc())
        .limit(limit).all()
    )


# ── Skill Profile CRUD ─────────────────────────────────────────────────────

def save_skill_profile_with_role(db, user_id: int, skills: list,
                                  target_role: str = None, source: str = "manual",
                                  resume_filename: str = None, metadata: dict = None):
    """Save compact profile metadata in the existing source field."""
    safe_filename = (resume_filename or "").replace("|", "_")
    encoded_metadata = quote(json.dumps(metadata or {}, separators=(",", ":")))
    combined_source = "|".join([source, target_role or "", safe_filename, encoded_metadata]).rstrip("|")
    profile = SkillProfile(
        user_id=user_id,
        skills_json=json.dumps(skills),
        source=combined_source
    )
    db.add(profile); db.commit(); db.refresh(profile)
    return profile

def get_latest_profile_with_role(db, user_id: int):
    """Get latest profile including target role."""
    profile = (
        db.query(SkillProfile)
        .filter(SkillProfile.user_id == user_id)
        .order_by(SkillProfile.created_at.desc())
        .first()
    )
    if not profile:
        return {
            "skills": [], "source": None, "target_role": None,
            "resume_filename": None, "education": [], "education_level": None,
            "years_experience": None, "seniority_level": None,
        }

    skills       = json.loads(profile.skills_json)
    source_parts = profile.source.split("|", 3) if profile.source else ["manual"]
    source       = source_parts[0]
    target_role  = source_parts[1] if len(source_parts) > 1 and source_parts[1] else None
    resume_filename = source_parts[2] if len(source_parts) > 2 and source_parts[2] else None
    try:
        metadata = json.loads(unquote(source_parts[3])) if len(source_parts) > 3 and source_parts[3] else {}
    except (json.JSONDecodeError, ValueError):
        metadata = {}

    return {
        "skills":      skills,
        "source":      source,
        "target_role": target_role,
        "resume_filename": resume_filename,
        "education": metadata.get("education", []),
        "education_level": metadata.get("education_level"),
        "years_experience": metadata.get("years_experience"),
        "seniority_level": metadata.get("seniority_level"),
        "created_at":  profile.created_at.isoformat()
    }


# ── Checklist CRUD ─────────────────────────────────────────────────────────

def get_checklist(db, user_id: int, target_role: str = None):
    query = db.query(ChecklistItem).filter(ChecklistItem.user_id == user_id)
    if target_role:
        query = query.filter(ChecklistItem.target_role == target_role)
    return query.order_by(ChecklistItem.created_at).all()

def upsert_checklist_item(db, user_id: int, skill: str,
                           target_role: str, completed: bool):
    item = db.query(ChecklistItem).filter(
        ChecklistItem.user_id     == user_id,
        ChecklistItem.skill       == skill,
        ChecklistItem.target_role == target_role
    ).first()

    if item:
        item.completed  = completed
        item.updated_at = datetime.utcnow()
    else:
        item = ChecklistItem(
            user_id=user_id, skill=skill,
            target_role=target_role, completed=completed
        )
        db.add(item)

    db.commit(); db.refresh(item)
    return item

def delete_checklist_item(db, user_id: int, skill: str, target_role: str):
    item = db.query(ChecklistItem).filter(
        ChecklistItem.user_id     == user_id,
        ChecklistItem.skill       == skill,
        ChecklistItem.target_role == target_role
    ).first()
    if item:
        db.delete(item); db.commit()
    return item

def get_checklist_progress(db, user_id: int, target_role: str):
    items = get_checklist(db, user_id, target_role)
    if not items:
        return 0
    completed = sum(1 for i in items if i.completed)
    return round(completed / len(items) * 100, 1)
