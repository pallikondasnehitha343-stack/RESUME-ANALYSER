"""Job description parser distinguishing required, preferred, and soft skills."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import List, Optional

from app.schemas import JobSkillRequirement
from app.services.taxonomy import load_taxonomy


PREFERRED_SECTION_RE = re.compile(
    r"^\s*(?:preferred|nice to have|bonus|good to have|optional|desired|plus)\b",
    re.IGNORECASE,
)
REQUIRED_SECTION_RE = re.compile(
    r"^\s*(?:required|requirements|qualifications|must have|minimum qualifications|what you bring|skills|responsibilities)\b",
    re.IGNORECASE,
)
PREFERRED_LINE_CUES = (
    "preferred",
    "nice to have",
    "nice-to-have",
    "bonus",
    "plus",
    "ideally",
    "optional",
    "desirable",
    "a plus",
    "advantageous",
)
EXPERIENCE_YEARS_RE = re.compile(
    r"\b(\d{1,2}(?:\.\d)?)\+?\s*(?:-\s*\d{1,2}\s*)?years?\s+(?:of\s+)?(?:experience|relevant experience|work experience)?",
    re.IGNORECASE,
)
EDUCATION_RE = re.compile(
    r"\b(?:Bachelor(?:'s)?|Master(?:'s)?|Ph\.?D|B\.?Tech|B\.?E\.?|M\.?Tech|M\.?S\.?|Computer Science|Information Technology|Engineering degree)\b[^.\n]{0,80}",
    re.IGNORECASE,
)


@dataclass
class ParsedJobDescription:
    required_skills: List[JobSkillRequirement]
    preferred_skills: List[JobSkillRequirement]
    soft_skills: List[JobSkillRequirement]
    min_experience_years: Optional[float]
    education_requirements: List[str]


def analyze_job_description(raw_text: str) -> ParsedJobDescription:
    """Extract structured skill requirements, experience, and education from a JD."""
    entries = load_taxonomy()

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    current_mode = "required"

    required_map: dict[str, JobSkillRequirement] = {}
    preferred_map: dict[str, JobSkillRequirement] = {}
    soft_map: dict[str, JobSkillRequirement] = {}

    for line in lines:
        if len(line) <= 65:
            if PREFERRED_SECTION_RE.search(line):
                current_mode = "preferred"
            elif REQUIRED_SECTION_RE.search(line):
                current_mode = "required"

        lower_line = line.lower()
        line_mode = current_mode
        if any(cue in lower_line for cue in PREFERRED_LINE_CUES):
            line_mode = "preferred"

        snippet = re.sub(r"\s+", " ", line).strip()
        if len(snippet) > 220:
            snippet = snippet[:217] + "..."

        for entry in entries:
            for _alias, pattern in entry.compiled_patterns:
                m = pattern.search(line)
                if not m:
                    continue

                if entry.category == "soft":
                    if entry.slug not in soft_map:
                        soft_map[entry.slug] = JobSkillRequirement(
                            canonical_name=entry.canonical_name,
                            slug=entry.slug,
                            category=entry.category,
                            esco_uri=entry.esco_uri,
                            requirement_level="soft",
                            matched_term=m.group(0),
                            evidence_snippet=snippet,
                        )
                elif line_mode == "preferred":
                    # Only place in preferred if not already marked required
                    if entry.slug not in required_map and entry.slug not in preferred_map:
                        preferred_map[entry.slug] = JobSkillRequirement(
                            canonical_name=entry.canonical_name,
                            slug=entry.slug,
                            category=entry.category,
                            esco_uri=entry.esco_uri,
                            requirement_level="preferred",
                            matched_term=m.group(0),
                            evidence_snippet=snippet,
                        )
                else:
                    # Promote to required if previously seen only in preferred
                    preferred_map.pop(entry.slug, None)
                    if entry.slug not in required_map:
                        required_map[entry.slug] = JobSkillRequirement(
                            canonical_name=entry.canonical_name,
                            slug=entry.slug,
                            category=entry.category,
                            esco_uri=entry.esco_uri,
                            requirement_level="required",
                            matched_term=m.group(0),
                            evidence_snippet=snippet,
                        )
                break

    exp_matches = [float(m.group(1)) for m in EXPERIENCE_YEARS_RE.finditer(raw_text)]
    min_exp = min(exp_matches) if exp_matches else None

    edu_matches = [re.sub(r"\s+", " ", m.group(0)).strip(" .,-") for m in EDUCATION_RE.finditer(raw_text)]
    edu_unique = list(dict.fromkeys(edu_matches))[:5]

    return ParsedJobDescription(
        required_skills=list(required_map.values()),
        preferred_skills=list(preferred_map.values()),
        soft_skills=list(soft_map.values()),
        min_experience_years=min_exp,
        education_requirements=edu_unique,
    )
