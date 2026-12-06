"""Pydantic request and response schemas for the Resume Analyzer API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------------
# Auth & User Schemas
# ---------------------------------------------------------------------------
class SignUpRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str = ""
    auth_mode: Literal["supabase", "local"]


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfileOut


# ---------------------------------------------------------------------------
# Skill Taxonomy & Explainable Evidence Schemas
# ---------------------------------------------------------------------------
class SkillEvidence(BaseModel):
    page: int = Field(ge=1)
    section: str
    snippet: str
    matched_term: str
    match_method: Literal["exact", "alias", "spacy_ner", "semantic"]
    confidence: float = Field(ge=0.0, le=1.0)


class ExtractedSkill(BaseModel):
    canonical_name: str
    slug: str
    category: Literal["technical", "soft", "tool", "domain", "language", "certification"]
    subcategory: str = "general"
    esco_uri: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[SkillEvidence] = Field(default_factory=list)


class TaxonomySkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    canonical_name: str
    slug: str
    esco_uri: str | None = None
    category: str
    subcategory: str
    aliases: list[str]
    description: str | None = None


# ---------------------------------------------------------------------------
# Candidate & Resume Schemas
# ---------------------------------------------------------------------------
class CandidateEducation(BaseModel):
    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    year_span: str | None = None
    raw_line: str


class CandidateExperience(BaseModel):
    role: str | None = None
    organization: str | None = None
    duration: str | None = None
    highlights: list[str] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    links: list[str] = Field(default_factory=list)
    summary: str | None = None
    estimated_years_experience: float | None = None
    sections_detected: list[str] = Field(default_factory=list)
    education: list[CandidateEducation] = Field(default_factory=list)
    experience: list[CandidateExperience] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class ResumeSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_size_bytes: int
    page_count: int
    extraction_method: str
    ocr_used: bool
    extraction_warnings: list[str]
    parsed_candidate: CandidateProfile
    extracted_skills: list[ExtractedSkill]
    created_at: datetime


class ResumeDetailOut(ResumeSummaryOut):
    raw_text: str


# ---------------------------------------------------------------------------
# Job Description Schemas
# ---------------------------------------------------------------------------
class JobSkillRequirement(BaseModel):
    canonical_name: str
    slug: str
    category: str
    esco_uri: str | None = None
    requirement_level: Literal["required", "preferred", "soft"]
    matched_term: str
    evidence_snippet: str


class JobCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    employment_type: str | None = Field(default=None, max_length=64)
    raw_text: str = Field(min_length=30, max_length=30000)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    company: str | None = None
    location: str | None = None
    employment_type: str | None = None
    raw_text: str
    required_skills: list[JobSkillRequirement]
    preferred_skills: list[JobSkillRequirement]
    soft_skills: list[JobSkillRequirement]
    min_experience_years: float | None = None
    education_requirements: list[str]
    created_at: datetime


# ---------------------------------------------------------------------------
# Analysis & Match Reporting Schemas
# ---------------------------------------------------------------------------
class SkillMatchDetail(BaseModel):
    skill_name: str
    slug: str
    category: str
    esco_uri: str | None = None
    requirement_level: Literal["required", "preferred", "soft"]
    match_status: Literal["matched", "partial", "missing"]
    similarity_score: float = Field(ge=0.0, le=1.0)
    match_method: Literal["exact", "alias", "spacy_ner", "semantic", "none"]
    explanation: str
    evidence_text: str | None = None
    evidence_section: str | None = None
    evidence_page: int | None = None
    related_resume_skill: str | None = None


class ImprovementSuggestion(BaseModel):
    priority: Literal["high", "medium", "low"]
    category: Literal[
        "missing_required_skill",
        "partial_skill_gap",
        "quantifiable_impact",
        "resume_structure",
        "keyword_alignment",
        "experience_framing",
    ]
    title: str
    rationale: str
    action_step: str
    related_skills: list[str] = Field(default_factory=list)


class ScoreComponent(BaseModel):
    name: str
    weight: float
    raw_score: float
    weighted_contribution: float
    explanation: str


class ScoreBreakdown(BaseModel):
    formula_description: str
    components: list[ScoreComponent]
    disclaimer: str


class AnalysisCreateRequest(BaseModel):
    resume_id: str
    job_description_id: str


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    resume_id: str
    job_description_id: str
    resume_filename: str | None = None
    job_title: str | None = None
    job_company: str | None = None
    overall_score: float
    required_skill_score: float
    preferred_skill_score: float
    semantic_similarity_score: float
    keyword_tfidf_score: float
    experience_alignment_score: float
    score_breakdown: ScoreBreakdown
    matched_skills: list[SkillMatchDetail]
    partial_skills: list[SkillMatchDetail]
    missing_skills: list[SkillMatchDetail]
    resume_extra_skills: list[ExtractedSkill]
    evidence_highlights: list[dict[str, Any]]
    improvement_suggestions: list[ImprovementSuggestion]
    summary_narrative: str
    model_metadata: dict[str, Any]
    created_at: datetime


class HealthOut(BaseModel):
    status: str
    database_mode: Literal["supabase_postgres", "sqlite_dev_fallback"]
    auth_mode: Literal["supabase", "local_dev_fallback"]
    spacy_model_loaded: bool
    semantic_embeddings_enabled: bool
    taxonomy_skill_count: int
