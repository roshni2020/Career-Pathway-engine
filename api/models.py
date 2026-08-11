# ── api/models.py ──────────────────────────────────────────────────────────
# Pydantic request schemas for all FastAPI endpoints.
# These define exactly what data goes IN to each endpoint. Responses are
# plain dicts returned straight from the engine layer.
# ──────────────────────────────────────────────────────────────────────────

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


# ── Auth schemas ───────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(..., min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=8, max_length=72)
    name: str = Field(..., min_length=1, max_length=100)

class LoginRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(..., min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=1, max_length=72)

class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=32, max_length=256)
    password: str = Field(..., min_length=8, max_length=72)

class AuthResponse(BaseModel):
    token:   str
    user_id: int
    name:    str
    email:   str


# ── Skill Gap schemas ──────────────────────────────────────────────────────

class SkillGapRequest(BaseModel):
    skills:      list[str] = Field(..., description="List of user skills")
    target_role: str       = Field(..., description="Target job role")
    user_name:   Optional[str] = None
    explain:     bool = True   # whether to call RAG explainer


# ── Roadmap schemas ────────────────────────────────────────────────────────

class RoadmapRequest(BaseModel):
    skills:      list[str]
    target_role: str
    n_steps:     int = Field(3, ge=1, le=10)
    explain:     bool = True


# ── Course schemas ─────────────────────────────────────────────────────────

class CoursesRequest(BaseModel):
    skills:      list[str]
    target_role: Optional[str] = None
    max_per_skill: int = 2
    explain:     bool = True


# ── Role schemas ───────────────────────────────────────────────────────────

class RoleOverviewRequest(BaseModel):
    role_name: str
    explain:   bool = False


# ── Compare schemas ────────────────────────────────────────────────────────

class CompareRequest(BaseModel):
    role1: str
    role2: str


# ── Role family ML prediction schemas ──────────────────────────────────────

class RoleFamilyRequest(BaseModel):
    skills: list[str] = Field(..., description="List of user skills")


# ── History schemas ────────────────────────────────────────────────────────

class SaveAnalysisRequest(BaseModel):
    user_id:     int
    target_role: str
    skills:      list[str]
    match_score: float
    result_json: dict
