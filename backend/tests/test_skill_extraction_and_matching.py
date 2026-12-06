"""Tests for candidate parsing, explainable skill extraction, JD parsing, and matching."""

from __future__ import annotations

from app.services.candidate_parser import parse_candidate_profile
from app.services.jd_analyzer import analyze_job_description
from app.services.matcher import evaluate_resume_against_job
from app.services.pdf_extractor import extract_pdf_text
from app.services.skill_extractor import extract_skills_with_evidence
from tests.conftest import make_sample_resume_pdf


SAMPLE_RESUME_PAGES = [
    """Priya Nair
priya.nair@example.com | +91 98200 11223 | Bengaluru
github.com/priyanair | linkedin.com/in/priyanair

Summary
B.Tech Information Technology graduate building backend APIs and NLP applications.

Technical Skills
Python, TypeScript, FastAPI, React, Next.js, PostgreSQL, Docker, Git, scikit-learn, spaCy

Experience
Backend Intern - CloudCraft Labs (2024 - 2025)
- Built REST API endpoints in FastAPI and PostgreSQL reducing query latency by 35%.
- Collaborated with frontend engineers via Git code review and Agile sprints.
""",
    """Projects
Explainable Resume Matcher
- Implemented PDF parsing and NLP skill extraction using Python and spaCy across 500+ resumes.

Education
B.Tech in Information Technology, National Institute of Technology (2021 - 2025)
""",
]

SAMPLE_JD = """
Junior Full-Stack & NLP Engineer
Requirements:
- Strong proficiency in Python, FastAPI, PostgreSQL, and TypeScript.
- Experience building REST APIs and React or Next.js web applications.
- Familiarity with Docker and Automated Testing (pytest).
- 1+ years of experience with software engineering or internship delivery.
- Bachelor's degree in Computer Science or Information Technology.

Preferred:
- Experience with Kubernetes and Amazon Web Services (AWS) is a plus.
- Strong Communication and Teamwork & Collaboration skills.
"""


def test_explainable_extraction_and_matching():
    pdf_bytes = make_sample_resume_pdf(SAMPLE_RESUME_PAGES)
    extracted = extract_pdf_text("priya_resume.pdf", pdf_bytes)
    candidate, segments = parse_candidate_profile(extracted.pages, extracted.full_text)

    assert candidate.email == "priya.nair@example.com"
    assert len(candidate.links) >= 2
    assert len(candidate.education) >= 1
    assert len(candidate.experience) >= 1

    skills = extract_skills_with_evidence(segments)
    slugs = {s.slug: s for s in skills}
    assert "python" in slugs
    assert "fastapi" in slugs
    assert "postgresql" in slugs
    assert any(ev.page == 1 and ev.section in {"Skills", "Experience"} for ev in slugs["fastapi"].evidence)
    assert any(ev.page == 2 and ev.section == "Projects" for ev in slugs["spacy"].evidence)

    parsed_jd = analyze_job_description(SAMPLE_JD)
    req_slugs = {s.slug for s in parsed_jd.required_skills}
    pref_slugs = {s.slug for s in parsed_jd.preferred_skills}
    soft_slugs = {s.slug for s in parsed_jd.soft_skills}

    assert "python" in req_slugs
    assert "fastapi" in req_slugs
    assert "kubernetes" in pref_slugs
    assert "aws" in pref_slugs
    assert "communication" in soft_slugs
    assert parsed_jd.min_experience_years == 1.0

    evaluation = evaluate_resume_against_job(
        resume_text=extracted.full_text,
        candidate=candidate,
        extracted_skills=skills,
        jd_text=SAMPLE_JD,
        required_skills=parsed_jd.required_skills,
        preferred_skills=parsed_jd.preferred_skills,
        soft_skills=parsed_jd.soft_skills,
        min_experience_years=parsed_jd.min_experience_years,
        education_requirements=parsed_jd.education_requirements,
    )

    assert 0.0 <= evaluation.overall_score <= 100.0
    matched_slugs = {s.slug for s in evaluation.matched_skills}
    partial_slugs = {s.slug for s in evaluation.partial_skills}
    missing_slugs = {s.slug for s in evaluation.missing_skills}

    assert "python" in matched_slugs
    assert "fastapi" in matched_slugs
    # Kubernetes is absent directly, but Docker is in resume -> partial match!
    assert "kubernetes" in partial_slugs
    assert "aws" in missing_slugs
    assert len(evaluation.improvement_suggestions) >= 1
    assert "does not predict hiring outcomes" in evaluation.score_breakdown.disclaimer.lower()
