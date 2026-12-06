"""Resume upload, parsing, and management endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, List

import pymupdf
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import Settings, get_settings
from app.db import get_db
from app.models import Resume
from app.schemas import ResumeDetailOut, ResumeSummaryOut, UserProfileOut
from app.services.candidate_parser import parse_candidate_profile
from app.services.pdf_extractor import PdfValidationError, extract_pdf_text
from app.services.skill_extractor import extract_skills_with_evidence


router = APIRouter(prefix="/api/resumes", tags=["resumes"])


def _safe_filename(raw_name: str | None) -> str:
    name = Path(raw_name or "resume.pdf").name.strip()
    return name[:255] or "resume.pdf"


@router.post("/upload", response_model=ResumeSummaryOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
) -> ResumeSummaryOut:
    """Upload a PDF resume, extract candidate details & explainable skills, and persist."""
    safe_name = _safe_filename(file.filename)
    content = await file.read()

    try:
        extracted = extract_pdf_text(
            filename=safe_name,
            content=content,
            max_size_bytes=settings.max_upload_size_bytes,
        )
    except PdfValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    candidate_profile, segments = parse_candidate_profile(extracted.pages, extracted.full_text)
    skills = extract_skills_with_evidence(segments)

    record = Resume(
        user_id=current_user.id,
        filename=extracted.filename,
        file_size_bytes=extracted.file_size_bytes,
        file_sha256=extracted.file_sha256,
        page_count=extracted.page_count,
        extraction_method=extracted.extraction_method,
        ocr_used=extracted.ocr_used,
        extraction_warnings=extracted.warnings,
        raw_text=extracted.full_text,
        parsed_candidate=candidate_profile.model_dump(),
        extracted_skills=[s.model_dump() for s in skills],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ResumeSummaryOut.model_validate(record)


@router.post("/sample", response_model=ResumeSummaryOut, status_code=status.HTTP_201_CREATED)
def create_sample_resume(
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ResumeSummaryOut:
    """Generate a realistic sample B.Tech IT resume PDF and run the full extraction pipeline."""
    sample_lines = [
        "Priya Nair",
        "priya.nair@example.com | +91 98200 11223 | Bengaluru, India",
        "github.com/priyanair | linkedin.com/in/priyanair",
        "",
        "Summary",
        "B.Tech Information Technology graduate building FastAPI backends, Next.js interfaces, and explainable NLP systems.",
        "",
        "Technical Skills",
        "Python, TypeScript, JavaScript, FastAPI, React, Next.js, PostgreSQL, Docker, Git, spaCy, scikit-learn, REST APIs",
        "",
        "Experience",
        "Backend & AI Engineering Intern - CloudCraft Labs (Jan 2024 - Present)",
        "- Built FastAPI REST APIs backed by PostgreSQL serving 15,000+ monthly requests with 38% lower latency.",
        "- Implemented automated testing with pytest and collaborated via Git code reviews in Agile sprints.",
        "",
        "Projects",
        "Explainable Resume Analyzer",
        "- Designed PDF text extraction with PyMuPDF and ESCO skill matching using spaCy and Sentence Transformers.",
        "",
        "Education",
        "B.Tech in Information Technology, National Institute of Technology (2021 - 2025)",
    ]
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    y = 48
    for line in sample_lines:
        if line:
            page.insert_text((48, y), line, fontsize=10.5)
        y += 16
    content = doc.tobytes()
    doc.close()

    extracted = extract_pdf_text(
        filename="sample_priya_nair_resume.pdf",
        content=content,
        max_size_bytes=settings.max_upload_size_bytes,
    )
    candidate_profile, segments = parse_candidate_profile(extracted.pages, extracted.full_text)
    skills = extract_skills_with_evidence(segments)

    record = Resume(
        user_id=current_user.id,
        filename=extracted.filename,
        file_size_bytes=extracted.file_size_bytes,
        file_sha256=extracted.file_sha256,
        page_count=extracted.page_count,
        extraction_method=extracted.extraction_method,
        ocr_used=extracted.ocr_used,
        extraction_warnings=extracted.warnings,
        raw_text=extracted.full_text,
        parsed_candidate=candidate_profile.model_dump(),
        extracted_skills=[s.model_dump() for s in skills],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ResumeSummaryOut.model_validate(record)


@router.get("", response_model=List[ResumeSummaryOut])
def list_resumes(
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> List[ResumeSummaryOut]:
    rows = db.scalars(
        select(Resume).where(Resume.user_id == current_user.id).order_by(Resume.created_at.desc())
    ).all()
    return [ResumeSummaryOut.model_validate(row) for row in rows]


@router.get("/{resume_id}", response_model=ResumeDetailOut)
def get_resume(
    resume_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ResumeDetailOut:
    record = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return ResumeDetailOut.model_validate(record)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: str,
    current_user: Annotated[UserProfileOut, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    record = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    db.delete(record)
    db.commit()
