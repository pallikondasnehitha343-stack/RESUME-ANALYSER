"""Job description submission, NLP requirement extraction, and management endpoints."""

from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import JobDescription
from app.schemas import JobCreateRequest, JobOut, UserProfileOut
from app.services.jd_analyzer import analyze_job_description


router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job_description(
    payload: JobCreateRequest,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> JobOut:
    parsed = analyze_job_description(payload.raw_text)
    record = JobDescription(
        user_id=current_user.id,
        title=payload.title.strip(),
        company=payload.company.strip() if payload.company else None,
        location=payload.location.strip() if payload.location else None,
        employment_type=payload.employment_type.strip() if payload.employment_type else None,
        raw_text=payload.raw_text.strip(),
        required_skills=[s.model_dump() for s in parsed.required_skills],
        preferred_skills=[s.model_dump() for s in parsed.preferred_skills],
        soft_skills=[s.model_dump() for s in parsed.soft_skills],
        min_experience_years=parsed.min_experience_years,
        education_requirements=parsed.education_requirements,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return JobOut.model_validate(record)


@router.get("", response_model=List[JobOut])
def list_job_descriptions(
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> List[JobOut]:
    rows = db.scalars(
        select(JobDescription)
        .where(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
    ).all()
    return [JobOut.model_validate(row) for row in rows]


@router.get("/{job_id}", response_model=JobOut)
def get_job_description(
    job_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> JobOut:
    record = db.scalar(
        select(JobDescription).where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return JobOut.model_validate(record)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_description(
    job_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    record = db.scalar(
        select(JobDescription).where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    db.delete(record)
    db.commit()
