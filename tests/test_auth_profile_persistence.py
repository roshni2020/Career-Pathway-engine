from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.db import (
    Base, User, create_password_reset, get_latest_profile_with_role,
    hash_password, save_skill_profile_with_role, use_password_reset,
    verify_password,
)


def _db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_password_reset_is_one_time_and_updates_password():
    db = _db()
    user = User(email="student@example.com", name="Student", password_hash=hash_password("old-password"))
    db.add(user); db.commit()
    token = create_password_reset(db, user.email)
    assert use_password_reset(db, token, "new-password") is True
    assert verify_password("new-password", user.password_hash)
    assert use_password_reset(db, token, "another-password") is False


def test_resume_profile_keeps_filename_and_target_role():
    db = _db()
    user = User(email="student@example.com", name="Student", password_hash=hash_password("password"))
    db.add(user); db.commit()
    save_skill_profile_with_role(
        db, user.id, ["Python", "RAG"], "AI Engineer",
        source="resume_upload", resume_filename="resume.pdf",
        metadata={
            "education": ["MSc Computer Science - Example University (2025)"],
            "education_level": "Master's",
            "years_experience": 2,
            "seniority_level": "Junior",
        },
    )
    profile = get_latest_profile_with_role(db, user.id)
    assert profile["skills"] == ["Python", "RAG"]
    assert profile["target_role"] == "AI Engineer"
    assert profile["resume_filename"] == "resume.pdf"
    assert profile["education_level"] == "Master's"
    assert profile["years_experience"] == 2
    assert profile["seniority_level"] == "Junior"
