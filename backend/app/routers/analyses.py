"""Resume-to-job matching analysis and downloadable report endpoints."""

from __future__ import annotations

import json
from typing import Annotated, List, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import (
    AnalysisSkillMatch,
    JobDescription,
    Resume,
    ResumeAnalysis,
    SkillTaxonomyRecord,
)
from app.schemas import (
    AnalysisCreateRequest,
    AnalysisOut,
    CandidateProfile,
    ExtractedSkill,
    JobSkillRequirement,
    UserProfileOut,
)
from app.services.matcher import evaluate_resume_against_job
from app.services.report_generator import build_markdown_report, build_pdf_report


router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _to_analysis_out(record: ResumeAnalysis, resume: Resume | None, job: JobDescription | None) -> AnalysisOut:
    return AnalysisOut(
        id=record.id,
        resume_id=record.resume_id,
        job_description_id=record.job_description_id,
        resume_filename=resume.filename if resume else None,
        job_title=job.title if job else None,
        job_company=job.company if job else None,
        overall_score=record.overall_score,
        required_skill_score=record.required_skill_score,
        preferred_skill_score=record.preferred_skill_score,
        semantic_similarity_score=record.semantic_similarity_score,
        keyword_tfidf_score=record.keyword_tfidf_score,
        experience_alignment_score=record.experience_alignment_score,
        score_breakdown=record.score_breakdown,  # type: ignore[arg-type]
        matched_skills=record.matched_skills,  # type: ignore[arg-type]
        partial_skills=record.partial_skills,  # type: ignore[arg-type]
        missing_skills=record.missing_skills,  # type: ignore[arg-type]
        resume_extra_skills=record.resume_extra_skills,  # type: ignore[arg-type]
        evidence_highlights=record.evidence_highlights,
        improvement_suggestions=record.improvement_suggestions,  # type: ignore[arg-type]
        summary_narrative=record.summary_narrative,
        model_metadata=record.model_metadata,
        created_at=record.created_at,
    )


@router.post("", response_model=AnalysisOut, status_code=status.HTTP_201_CREATED)
def run_analysis(
    payload: AnalysisCreateRequest,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AnalysisOut:
    resume = db.scalar(
        select(Resume).where(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
    )
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    job = db.scalar(
        select(JobDescription).where(
            JobDescription.id == payload.job_description_id,
            JobDescription.user_id == current_user.id,
        )
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    candidate = CandidateProfile.model_validate(resume.parsed_candidate)
    extracted_skills = [ExtractedSkill.model_validate(s) for s in resume.extracted_skills]
    req_skills = [JobSkillRequirement.model_validate(s) for s in job.required_skills]
    pref_skills = [JobSkillRequirement.model_validate(s) for s in job.preferred_skills]
    soft_skills = [JobSkillRequirement.model_validate(s) for s in job.soft_skills]

    evaluation = evaluate_resume_against_job(
        resume_text=resume.raw_text,
        candidate=candidate,
        extracted_skills=extracted_skills,
        jd_text=job.raw_text,
        required_skills=req_skills,
        preferred_skills=pref_skills,
        soft_skills=soft_skills,
        min_experience_years=job.min_experience_years,
        education_requirements=job.education_requirements,
    )

    analysis_record = ResumeAnalysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=job.id,
        overall_score=evaluation.overall_score,
        required_skill_score=evaluation.required_skill_score,
        preferred_skill_score=evaluation.preferred_skill_score,
        semantic_similarity_score=evaluation.semantic_similarity_score,
        keyword_tfidf_score=evaluation.keyword_tfidf_score,
        experience_alignment_score=evaluation.experience_alignment_score,
        score_breakdown=evaluation.score_breakdown.model_dump(),
        matched_skills=[s.model_dump() for s in evaluation.matched_skills],
        partial_skills=[s.model_dump() for s in evaluation.partial_skills],
        missing_skills=[s.model_dump() for s in evaluation.missing_skills],
        resume_extra_skills=[s.model_dump() for s in evaluation.resume_extra_skills],
        evidence_highlights=evaluation.evidence_highlights,
        improvement_suggestions=[s.model_dump() for s in evaluation.improvement_suggestions],
        summary_narrative=evaluation.summary_narrative,
        model_metadata=evaluation.model_metadata,
    )
    db.add(analysis_record)
    db.flush()

    taxonomy_id_by_slug = {
        row.slug: row.id for row in db.scalars(select(SkillTaxonomyRecord)).all()
    }
    for detail in [*evaluation.matched_skills, *evaluation.partial_skills, *evaluation.missing_skills]:
        db.add(
            AnalysisSkillMatch(
                analysis_id=analysis_record.id,
                user_id=current_user.id,
                skill_name=detail.skill_name,
                taxonomy_id=taxonomy_id_by_slug.get(detail.slug),
                requirement_level=detail.requirement_level,
                match_status=detail.match_status,
                similarity_score=detail.similarity_score,
                match_method=detail.match_method,
                evidence_text=detail.evidence_text,
                evidence_section=detail.evidence_section,
                evidence_page=detail.evidence_page,
            )
        )

    db.commit()
    db.refresh(analysis_record)
    return _to_analysis_out(analysis_record, resume, job)


@router.get("", response_model=List[AnalysisOut])
def list_analyses(
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> List[AnalysisOut]:
    rows = db.scalars(
        select(ResumeAnalysis)
        .where(ResumeAnalysis.user_id == current_user.id)
        .order_by(ResumeAnalysis.created_at.desc())
    ).all()
    return [_to_analysis_out(row, row.resume, row.job_description) for row in rows]


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(
    analysis_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AnalysisOut:
    record = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    return _to_analysis_out(record, record.resume, record.job_description)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(
    analysis_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    record = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")
    db.delete(record)
    db.commit()


@router.get("/{analysis_id}/report")
def download_analysis_report(
    analysis_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    format: Literal["pdf", "markdown", "json"] = Query(default="pdf"),
) -> Response:
    record = db.scalar(
        select(ResumeAnalysis).where(
            ResumeAnalysis.id == analysis_id,
            ResumeAnalysis.user_id == current_user.id,
        )
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    analysis_out = _to_analysis_out(record, record.resume, record.job_description)
    base_name = f"resume-analysis-{analysis_id[:8]}"

    if format == "pdf":
        pdf_bytes = build_pdf_report(analysis_out)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{base_name}.pdf"'},
        )

    if format == "markdown":
        md = build_markdown_report(analysis_out)
        return Response(
            content=md.encode("utf-8"),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{base_name}.md"'},
        )

    payload = json.dumps(analysis_out.model_dump(mode="json"), indent=2)
    return Response(
        content=payload.encode("utf-8"),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{base_name}.json"'},
    )
