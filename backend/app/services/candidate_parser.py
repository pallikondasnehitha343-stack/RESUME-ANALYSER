"""Resume section segmentation and structured candidate information parser."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
import re
from typing import List, Optional

import spacy

from app.schemas import CandidateEducation, CandidateExperience, CandidateProfile
from app.services.pdf_extractor import ExtractedPage


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3,4}\)?[\s\-.]?)\d{3,4}[\s\-.]?\d{4}")
URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:linkedin\.com/in/[A-Za-z0-9\-_%]+|github\.com/[A-Za-z0-9\-_]+|[A-Za-z0-9\-]+\.(?:dev|io|me|com|org)(?:/[^\s,)]*)?)",
    re.IGNORECASE,
)
YEAR_RANGE_RE = re.compile(
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?((?:19|20)\d{2})\s*(?:[-–—]|to)\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+)?(present|current|now|(?:19|20)\d{2})\b",
    re.IGNORECASE,
)
EXPLICIT_YEARS_RE = re.compile(r"\b(\d{1,2}(?:\.\d)?)\+?\s+years?\s+of\s+(?:experience|exp)\b", re.IGNORECASE)

SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "objective", "career objective", "about me"},
    "skills": {
        "skills",
        "technical skills",
        "core competencies",
        "core skills",
        "technologies",
        "skills & tools",
        "skills & technologies",
        "technical proficiencies",
        "tech stack",
    },
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "work history",
        "employment",
        "employment history",
        "internships",
        "internship experience",
    },
    "projects": {"projects", "academic projects", "personal projects", "key projects", "selected projects"},
    "education": {"education", "academic background", "qualifications", "academic qualifications"},
    "certifications": {"certifications", "certificates", "licenses & certifications", "achievements", "awards"},
}

DEGREE_RE = re.compile(
    r"\b(B\.?Tech|B\.?E\.?|B\.?Sc|B\.?S\.?|B\.?A\.?|B\.?Com|BCA|BBA|M\.?Tech|M\.?Sc|M\.?S\.?|M\.?A\.?|MCA|MBA|Ph\.?D|Bachelor(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?|Master(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?|Associate(?:'s)?|Diploma|High School)\b",
    re.IGNORECASE,
)


@dataclass
class TextSegment:
    page: int
    section: str
    text: str


@lru_cache(maxsize=1)
def get_spacy_nlp():
    """Load spaCy model once with safe fallback to blank English pipeline."""
    try:
        return spacy.load("en_core_web_sm")
    except Exception:
        return spacy.blank("en")


def _normalize_header(line: str) -> Optional[str]:
    cleaned = re.sub(r"[^a-zA-Z\s&/]", "", line).strip().lower()
    if not cleaned or len(cleaned) > 45:
        return None
    for canonical, aliases in SECTION_HEADERS.items():
        if cleaned in aliases:
            return canonical
    return None


def segment_resume_pages(pages: List[ExtractedPage]) -> List[TextSegment]:
    """Split page texts into section-tagged lines/sentences with page provenance."""
    segments: List[TextSegment] = []
    current_section = "Header"

    for page in pages:
        for raw_line in page.text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            detected = _normalize_header(line)
            if detected:
                current_section = detected.capitalize()
                continue
            segments.append(TextSegment(page=page.page_number, section=current_section, text=line))

    return segments


def _extract_name(lines: List[str]) -> Optional[str]:
    top_text = "\n".join(lines[:8])
    nlp = get_spacy_nlp()
    if "ner" in nlp.pipe_names:
        doc = nlp(top_text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                candidate = ent.text.splitlines()[0].strip()
                if (
                    2 <= len(candidate.split()) <= 4
                    and not EMAIL_RE.search(candidate)
                    and _normalize_header(candidate) is None
                ):
                    return candidate

    # Heuristic fallback: first short title-cased line without email/phone/URL
    for line in lines[:5]:
        clean = line.strip()
        if (
            2 <= len(clean.split()) <= 4
            and len(clean) <= 45
            and not EMAIL_RE.search(clean)
            and not PHONE_RE.search(clean)
            and not URL_RE.search(clean)
            and not any(ch.isdigit() for ch in clean)
        ):
            return clean
    return None


def _estimate_experience_years(full_text: str, experience_lines: List[str]) -> Optional[float]:
    explicit = [float(m.group(1)) for m in EXPLICIT_YEARS_RE.finditer(full_text)]
    if explicit:
        return round(max(explicit), 1)

    target_text = "\n".join(experience_lines) if experience_lines else ""
    if not target_text:
        return None

    current_year = datetime.now().year
    spans: list[tuple[int, int]] = []
    for m in YEAR_RANGE_RE.finditer(target_text):
        start_y = int(m.group(1))
        end_raw = m.group(2).lower()
        end_y = current_year if end_raw in {"present", "current", "now"} else int(end_raw)
        if 1980 <= start_y <= end_y <= current_year + 1:
            spans.append((start_y, end_y))

    if not spans:
        return None

    # Merge overlapping year spans so parallel roles aren't double-counted
    spans.sort()
    merged: list[list[int]] = []
    for s, e in spans:
        if not merged or s > merged[-1][1]:
            merged.append([s, e])
        else:
            merged[-1][1] = max(merged[-1][1], e)
    total = sum(max(0.5, float(e - s)) for s, e in merged)
    return round(min(total, 40.0), 1)


def parse_candidate_profile(pages: List[ExtractedPage], full_text: str) -> tuple[CandidateProfile, List[TextSegment]]:
    """Extract structured candidate metadata and section segments from a resume."""
    segments = segment_resume_pages(pages)
    all_lines = [seg.text for seg in segments]

    email_match = EMAIL_RE.search(full_text)
    phone_match = PHONE_RE.search(full_text)
    raw_links = URL_RE.findall(full_text)
    # Deduplicate links cleanly while ignoring email domains
    email_domain = email_match.group(0).split("@")[1].lower() if email_match else ""
    links: List[str] = []
    for link in raw_links:
        normalized = link if link.lower().startswith("http") else f"https://{link}"
        if email_domain and link.lower() == email_domain:
            continue
        if normalized not in links:
            links.append(normalized)

    location = None
    nlp = get_spacy_nlp()
    if "ner" in nlp.pipe_names:
        header_sample = "\n".join(all_lines[:10])
        doc = nlp(header_sample)
        gpes = [ent.text.strip() for ent in doc.ents if ent.label_ == "GPE"]
        if gpes:
            location = ", ".join(dict.fromkeys(gpes[:2]))

    by_section: dict[str, List[str]] = {}
    for seg in segments:
        by_section.setdefault(seg.section, []).append(seg.text)

    summary_lines = by_section.get("Summary", [])
    summary = " ".join(summary_lines[:4]).strip() or None

    education_entries: List[CandidateEducation] = []
    for line in by_section.get("Education", []):
        deg_match = DEGREE_RE.search(line)
        year_match = YEAR_RANGE_RE.search(line) or re.search(r"\b(19|20)\d{2}\b", line)
        if deg_match or year_match or len(education_entries) < 3:
            education_entries.append(
                CandidateEducation(
                    degree=deg_match.group(0) if deg_match else None,
                    year_span=year_match.group(0) if year_match else None,
                    raw_line=line,
                )
            )

    experience_lines = by_section.get("Experience", [])
    experience_entries: List[CandidateExperience] = []
    current_exp: CandidateExperience | None = None
    for line in experience_lines:
        is_bullet = line.startswith(("•", "-", "*", "–"))
        has_dates = bool(YEAR_RANGE_RE.search(line))
        if not is_bullet and (has_dates or current_exp is None or len(line) < 90):
            if current_exp is not None and (current_exp.highlights or current_exp.role):
                experience_entries.append(current_exp)
            dur_match = YEAR_RANGE_RE.search(line)
            current_exp = CandidateExperience(
                role=line,
                duration=dur_match.group(0) if dur_match else None,
                highlights=[],
            )
        elif current_exp is not None:
            current_exp.highlights.append(line.lstrip("•-*– ").strip())
    if current_exp is not None:
        experience_entries.append(current_exp)

    projects = [
        line.lstrip("•-*– ").strip()
        for line in by_section.get("Projects", [])
        if len(line.strip()) > 8
    ][:12]

    certifications = [
        line.lstrip("•-*– ").strip()
        for line in by_section.get("Certifications", [])
        if len(line.strip()) > 4
    ][:10]

    sections_detected = list(dict.fromkeys(seg.section for seg in segments if seg.section != "Header"))

    profile = CandidateProfile(
        full_name=_extract_name(all_lines),
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0).strip() if phone_match else None,
        location=location,
        links=links[:6],
        summary=summary,
        estimated_years_experience=_estimate_experience_years(full_text, experience_lines),
        sections_detected=sections_detected,
        education=education_entries[:6],
        experience=experience_entries[:8],
        projects=projects,
        certifications=certifications,
    )
    return profile, segments
