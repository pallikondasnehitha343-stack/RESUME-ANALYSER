"""SQLAlchemy ORM models aligned with the Supabase PostgreSQL schema."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


JSONType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class LocalUser(Base):
    """Local dev fallback user table (used only when Supabase Auth is not configured)."""

    __tablename__ = "local_users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Profile(Base):
    """User profile aligned with public.profiles."""

    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_role: Mapped[str | None] = mapped_column(String(200), nullable=True)
    experience_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class SkillTaxonomyRecord(Base):
    """Controlled skill taxonomy record aligned with public.skill_taxonomy."""

    __tablename__ = "skill_taxonomy"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_new_uuid)
    canonical_name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    esco_uri: Mapped[str | None] = mapped_column(String(500), nullable=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    subcategory: Mapped[str] = mapped_column(String(64), nullable=False, default="general")
    aliases: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Resume(Base):
    """Uploaded & parsed resume record aligned with public.resumes."""

    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    extraction_method: Mapped[str] = mapped_column(String(32), nullable=False)
    ocr_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    extraction_warnings: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_candidate: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    extracted_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    analyses: Mapped[list["ResumeAnalysis"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )


class JobDescription(Base):
    """Job description record aligned with public.job_descriptions."""

    __tablename__ = "job_descriptions"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    employment_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    required_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    preferred_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    soft_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    min_experience_years: Mapped[float | None] = mapped_column(Float, nullable=True)
    education_requirements: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    analyses: Mapped[list["ResumeAnalysis"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )


class ResumeAnalysis(Base):
    """Resume-to-Job match analysis aligned with public.resume_analyses."""

    __tablename__ = "resume_analyses"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    resume_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    required_skill_score: Mapped[float] = mapped_column(Float, nullable=False)
    preferred_skill_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    keyword_tfidf_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_alignment_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    matched_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    partial_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    missing_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    resume_extra_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    evidence_highlights: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    improvement_suggestions: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    summary_narrative: Mapped[str] = mapped_column(Text, nullable=False)
    model_metadata: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="analyses")
    job_description: Mapped["JobDescription"] = relationship(back_populates="analyses")
    skill_matches: Mapped[list["AnalysisSkillMatch"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class AnalysisSkillMatch(Base):
    """Normalized skill-level match record aligned with public.analysis_skill_matches."""

    __tablename__ = "analysis_skill_matches"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=_new_uuid)
    analysis_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("resume_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    skill_name: Mapped[str] = mapped_column(String(160), nullable=False)
    taxonomy_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), nullable=True)
    requirement_level: Mapped[str] = mapped_column(String(32), nullable=False)
    match_status: Mapped[str] = mapped_column(String(32), nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_method: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_section: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evidence_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    analysis: Mapped["ResumeAnalysis"] = relationship(back_populates="skill_matches")
