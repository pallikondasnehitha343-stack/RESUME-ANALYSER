"""Hybrid explainable resume-to-job matching, scoring, and recommendation engine."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import get_settings
from app.schemas import (
    CandidateProfile,
    ExtractedSkill,
    ImprovementSuggestion,
    JobSkillRequirement,
    ScoreBreakdown,
    ScoreComponent,
    SkillMatchDetail,
)
from app.services.taxonomy import taxonomy_by_slug


logger = logging.getLogger(__name__)

# Domain-informed skill relatedness pairs for transparent partial matching
RELATED_SKILL_GROUPS: list[set[str]] = [
    {"postgresql", "mysql", "sql", "mongodb", "supabase"},
    {"docker", "kubernetes", "cicd", "terraform", "linux"},
    {"aws", "gcp", "azure"},
    {"react", "nextjs", "vuejs", "angular", "typescript", "javascript"},
    {"fastapi", "django", "flask", "expressjs", "spring-boot", "rest-apis"},
    {"machine-learning", "deep-learning", "nlp", "llm", "scikit-learn", "pytorch", "tensorflow"},
    {"spacy", "nlp", "huggingface", "scikit-learn"},
    {"pandas", "numpy", "data-analysis", "sql"},
    {"automated-testing", "cicd"},
    {"communication", "teamwork", "leadership"},
]

QUANT_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?%|\b\d+\+?\s*(?:users|requests|ms|seconds|projects|models|hours|x)\b", re.IGNORECASE)


@dataclass
class MatchEvaluationResult:
    overall_score: float
    required_skill_score: float
    preferred_skill_score: float
    semantic_similarity_score: float
    keyword_tfidf_score: float
    experience_alignment_score: float
    score_breakdown: ScoreBreakdown
    matched_skills: List[SkillMatchDetail]
    partial_skills: List[SkillMatchDetail]
    missing_skills: List[SkillMatchDetail]
    resume_extra_skills: List[ExtractedSkill]
    evidence_highlights: List[Dict[str, Any]]
    improvement_suggestions: List[ImprovementSuggestion]
    summary_narrative: str
    model_metadata: Dict[str, Any]


@lru_cache(maxsize=1)
def _load_embedding_model():
    """Load SentenceTransformer from local cache first; return None if disabled/unavailable."""
    settings = get_settings()
    if not settings.enable_semantic_embeddings:
        return None
    try:
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from sentence_transformers import SentenceTransformer

        try:
            return SentenceTransformer(settings.embedding_model_name, local_files_only=True)
        except Exception:
            return SentenceTransformer(settings.embedding_model_name)
    except Exception as exc:
        logger.warning("SentenceTransformer unavailable, falling back to TF-IDF similarity: %s", exc)
        return None


def _compute_tfidf_similarity(text_a: str, text_b: str) -> float:
    if not text_a.strip() or not text_b.strip():
        return 0.0
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        max_features=3000,
    )
    try:
        matrix = vectorizer.fit_transform([text_a, text_b])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return max(0.0, min(1.0, sim))
    except ValueError:
        return 0.0


def _compute_semantic_similarity(resume_text: str, jd_text: str) -> tuple[float, str, bool]:
    """Compute semantic similarity using Sentence Transformers or TF-IDF fallback."""
    model = _load_embedding_model()
    if model is not None:
        # Chunk long resumes into overlapping paragraphs so full content is represented
        resume_chunks = [p.strip() for p in re.split(r"\n{2,}", resume_text) if len(p.strip()) > 30][:12]
        if not resume_chunks:
            resume_chunks = [resume_text[:1500]]
        jd_summary = jd_text[:2000]
        try:
            jd_vec = model.encode([jd_summary], normalize_embeddings=True)[0]
            chunk_vecs = model.encode(resume_chunks, normalize_embeddings=True)
            sims = np.dot(chunk_vecs, jd_vec)
            # Combine overall mean and top chunk resonance for balanced document-level similarity
            top_k = float(np.mean(np.sort(sims)[-min(3, len(sims)):]))
            mean_all = float(np.mean(sims))
            blended = max(0.0, min(1.0, 0.65 * top_k + 0.35 * mean_all))
            return blended, get_settings().embedding_model_name, True
        except Exception as exc:
            logger.warning("Embedding inference failed, using TF-IDF fallback: %s", exc)

    tfidf_fallback = _compute_tfidf_similarity(resume_text, jd_text)
    return tfidf_fallback, "tfidf-cosine-fallback", False


def _find_related_resume_skill(
    req_slug: str,
    req_name: str,
    resume_skills_by_slug: Dict[str, ExtractedSkill],
    model,
) -> Optional[Tuple[ExtractedSkill, float, str]]:
    """Find a partially matching skill in the resume via taxonomy relatedness or embedding similarity."""
    taxonomy = taxonomy_by_slug()
    req_entry = taxonomy.get(req_slug)

    # 1. Check domain relatedness groups and matching subcategory
    candidates: list[tuple[ExtractedSkill, float, str]] = []
    for res_slug, res_skill in resume_skills_by_slug.items():
        if res_slug == req_slug:
            continue
        same_group = any(req_slug in grp and res_slug in grp for grp in RELATED_SKILL_GROUPS)
        same_subcat = (
            req_entry is not None
            and res_skill.subcategory == req_entry.subcategory
            and req_entry.subcategory != "general"
        )
        if same_group:
            candidates.append(
                (
                    res_skill,
                    0.68,
                    f"Related domain skill '{res_skill.canonical_name}' found in resume ({res_skill.subcategory.replace('_', ' ')}).",
                )
            )
        elif same_subcat:
            candidates.append(
                (
                    res_skill,
                    0.56,
                    f"Adjacent '{res_skill.subcategory.replace('_', ' ')}' skill '{res_skill.canonical_name}' found in resume.",
                )
            )

    if candidates:
        candidates.sort(key=lambda item: -item[1])
        return candidates[0]

    # 2. Check embedding similarity between requirement name and extracted skills
    if model is not None and resume_skills_by_slug:
        try:
            res_list = list(resume_skills_by_slug.values())
            req_vec = model.encode([req_name], normalize_embeddings=True)[0]
            res_vecs = model.encode([s.canonical_name for s in res_list], normalize_embeddings=True)
            sims = np.dot(res_vecs, req_vec)
            best_idx = int(np.argmax(sims))
            best_sim = float(sims[best_idx])
            if best_sim >= 0.52:
                best_skill = res_list[best_idx]
                return (
                    best_skill,
                    round(min(0.79, best_sim), 4),
                    f"Semantic similarity ({best_sim:.2f}) with resume skill '{best_skill.canonical_name}'.",
                )
        except Exception:
            pass

    return None


def _score_experience_alignment(
    candidate: CandidateProfile,
    min_exp_years: Optional[float],
    edu_requirements: List[str],
) -> tuple[float, str]:
    """Compute an explainable experience and qualification alignment score (0-100)."""
    if min_exp_years is None and not edu_requirements:
        has_sections = len(candidate.experience) + len(candidate.projects) + len(candidate.education) > 0
        score = 85.0 if has_sections else 60.0
        return score, "Job description specifies no minimum years; scored based on documented experience, projects, and education."

    parts: list[float] = []
    notes: list[str] = []

    if min_exp_years is not None:
        cand_years = candidate.estimated_years_experience
        if cand_years is not None:
            ratio = min(1.0, cand_years / max(min_exp_years, 0.5))
            exp_pts = round(ratio * 100.0, 2)
            parts.append(exp_pts)
            notes.append(f"Estimated {cand_years:.1f} yrs vs {min_exp_years:.1f} yrs target")
        elif candidate.projects or candidate.experience:
            parts.append(55.0)
            notes.append(f"Target asks for {min_exp_years:.1f}+ yrs; project/internship work detected without full year spans")
        else:
            parts.append(25.0)
            notes.append(f"Target asks for {min_exp_years:.1f}+ yrs; no dated experience found")

    if edu_requirements:
        if candidate.education:
            parts.append(95.0)
            notes.append("Education section present and aligned")
        else:
            parts.append(40.0)
            notes.append("Education requirements noted in JD, but no education entries parsed")

    final_score = round(sum(parts) / len(parts), 2) if parts else 75.0
    return final_score, "; ".join(notes)


def _generate_suggestions(
    candidate: CandidateProfile,
    resume_text: str,
    missing_skills: List[SkillMatchDetail],
    partial_skills: List[SkillMatchDetail],
    keyword_score: float,
) -> List[ImprovementSuggestion]:
    """Build grounded, actionable resume improvement suggestions without fabricating claims."""
    suggestions: List[ImprovementSuggestion] = []

    missing_required = [s for s in missing_skills if s.requirement_level == "required"]
    if missing_required:
        names = [s.skill_name for s in missing_required[:5]]
        suggestions.append(
            ImprovementSuggestion(
                priority="high",
                category="missing_required_skill",
                title=f"Address {len(missing_required)} missing required skill(s)",
                rationale=(
                    "The job description lists these as required qualifications, and no direct or adjacent "
                    "evidence appeared in your resume."
                ),
                action_step=(
                    f"If you have hands-on academic, internship, or personal project experience with {', '.join(names)}, "
                    "add specific bullet points describing what you built and the outcome. Otherwise, prioritize "
                    "a focused project or certification to close the gap."
                ),
                related_skills=names,
            )
        )

    if partial_skills:
        names = [s.skill_name for s in partial_skills[:4]]
        pairs = ", ".join(
            f"{s.skill_name} (currently evidenced via {s.related_resume_skill})"
            for s in partial_skills[:3]
            if s.related_resume_skill
        )
        suggestions.append(
            ImprovementSuggestion(
                priority="medium",
                category="partial_skill_gap",
                title="Bridge adjacent skills to target technologies",
                rationale=f"You already show transferable foundations for: {pairs or ', '.join(names)}.",
                action_step=(
                    "Highlight transferable principles explicitly in your project/experience bullets and "
                    "demonstrate target-tool familiarity if you have used these technologies in coursework or labs."
                ),
                related_skills=names,
            )
        )

    quant_hits = len(QUANT_METRIC_RE.findall(resume_text))
    if quant_hits < 2:
        suggestions.append(
            ImprovementSuggestion(
                priority="high",
                category="quantifiable_impact",
                title="Add measurable outcomes to experience and project bullets",
                rationale=(
                    "Few quantitative metrics (percentages, latency reductions, dataset sizes, or user counts) "
                    "were detected in your resume text."
                ),
                action_step=(
                    "Strengthen existing bullets with verifiable metrics—for example: 'Built a FastAPI endpoint "
                    "serving 1,000+ test records with sub-120ms response time' or 'Improved classification F1 score by 8%'."
                ),
                related_skills=[],
            )
        )

    missing_sections = [
        sec for sec in ("Summary", "Skills", "Projects", "Experience")
        if sec not in candidate.sections_detected
    ]
    if missing_sections:
        suggestions.append(
            ImprovementSuggestion(
                priority="medium",
                category="resume_structure",
                title="Add clear standard section headings",
                rationale=f"Could not clearly detect standard section heading(s): {', '.join(missing_sections)}.",
                action_step=(
                    "Use clean, single-column headings (e.g., Summary, Technical Skills, Experience, Projects, Education) "
                    "so both human reviewers and document parsers can locate your qualifications reliably."
                ),
                related_skills=[],
            )
        )

    if keyword_score < 35.0:
        suggestions.append(
            ImprovementSuggestion(
                priority="low",
                category="keyword_alignment",
                title="Align domain terminology with the job description",
                rationale=(
                    f"TF-IDF lexical overlap is {keyword_score:.1f}%, suggesting your resume uses different terminology "
                    "for concepts described in the job posting."
                ),
                action_step=(
                    "Mirror authentic domain phrasing from the job description where it accurately reflects your work "
                    "(e.g., writing both 'Natural Language Processing (NLP)' and specific task names like 'named entity recognition')."
                ),
                related_skills=[],
            )
        )

    missing_soft = [s for s in missing_skills if s.requirement_level == "soft"]
    if missing_soft:
        soft_names = [s.skill_name for s in missing_soft[:3]]
        suggestions.append(
            ImprovementSuggestion(
                priority="low",
                category="experience_framing",
                title="Demonstrate soft skills through concrete collaboration examples",
                rationale=f"The role emphasizes {', '.join(soft_names)}, which were not explicitly evidenced.",
                action_step=(
                    "Rather than listing soft skills alone, weave them into project bullets (e.g., 'Collaborated with "
                    "a 4-member team via Git pull requests and sprint reviews to deliver...')."
                ),
                related_skills=soft_names,
            )
        )

    return suggestions


def evaluate_resume_against_job(
    resume_text: str,
    candidate: CandidateProfile,
    extracted_skills: List[ExtractedSkill],
    jd_text: str,
    required_skills: List[JobSkillRequirement],
    preferred_skills: List[JobSkillRequirement],
    soft_skills: List[JobSkillRequirement],
    min_experience_years: Optional[float],
    education_requirements: List[str],
) -> MatchEvaluationResult:
    """Compare a parsed resume against an analyzed job description with full explainability."""
    resume_skills_by_slug = {skill.slug: skill for skill in extracted_skills}
    model = _load_embedding_model()

    all_jd_reqs = [*required_skills, *preferred_skills, *soft_skills]

    matched_skills: List[SkillMatchDetail] = []
    partial_skills: List[SkillMatchDetail] = []
    missing_skills: List[SkillMatchDetail] = []
    evidence_highlights: List[Dict[str, Any]] = []

    for req in all_jd_reqs:
        direct = resume_skills_by_slug.get(req.slug)
        if direct is not None:
            top_ev = direct.evidence[0] if direct.evidence else None
            detail = SkillMatchDetail(
                skill_name=req.canonical_name,
                slug=req.slug,
                category=req.category,
                esco_uri=req.esco_uri,
                requirement_level=req.requirement_level,
                match_status="matched",
                similarity_score=round(direct.confidence, 4),
                match_method=top_ev.match_method if top_ev else "exact",
                explanation=(
                    f"Direct taxonomy match found in {top_ev.section} (Page {top_ev.page}) via '{top_ev.matched_term}'."
                    if top_ev
                    else "Direct taxonomy match found in resume."
                ),
                evidence_text=top_ev.snippet if top_ev else None,
                evidence_section=top_ev.section if top_ev else None,
                evidence_page=top_ev.page if top_ev else None,
            )
            matched_skills.append(detail)
            if top_ev:
                evidence_highlights.append(
                    {
                        "skill": req.canonical_name,
                        "requirement_level": req.requirement_level,
                        "section": top_ev.section,
                        "page": top_ev.page,
                        "snippet": top_ev.snippet,
                        "confidence": direct.confidence,
                    }
                )
            continue

        partial = _find_related_resume_skill(req.slug, req.canonical_name, resume_skills_by_slug, model)
        if partial is not None:
            rel_skill, sim, reason = partial
            top_ev = rel_skill.evidence[0] if rel_skill.evidence else None
            partial_skills.append(
                SkillMatchDetail(
                    skill_name=req.canonical_name,
                    slug=req.slug,
                    category=req.category,
                    esco_uri=req.esco_uri,
                    requirement_level=req.requirement_level,
                    match_status="partial",
                    similarity_score=round(sim, 4),
                    match_method="semantic",
                    explanation=reason,
                    evidence_text=top_ev.snippet if top_ev else None,
                    evidence_section=top_ev.section if top_ev else None,
                    evidence_page=top_ev.page if top_ev else None,
                    related_resume_skill=rel_skill.canonical_name,
                )
            )
        else:
            missing_skills.append(
                SkillMatchDetail(
                    skill_name=req.canonical_name,
                    slug=req.slug,
                    category=req.category,
                    esco_uri=req.esco_uri,
                    requirement_level=req.requirement_level,
                    match_status="missing",
                    similarity_score=0.0,
                    match_method="none",
                    explanation=f"No direct or closely related evidence found for '{req.canonical_name}'.",
                )
            )

    def _coverage_score(level_filter: set[str]) -> float:
        items = [s for s in [*matched_skills, *partial_skills, *missing_skills] if s.requirement_level in level_filter]
        if not items:
            return 100.0
        pts = 0.0
        for item in items:
            if item.match_status == "matched":
                pts += 1.0
            elif item.match_status == "partial":
                pts += 0.5
        return round((pts / len(items)) * 100.0, 2)

    required_score = _coverage_score({"required"})
    preferred_score = _coverage_score({"preferred", "soft"})

    # Calibration note: raw cosine similarity for resume-JD text normally sits around 0.20-0.75
    # for dense embeddings and 0.12-0.45 for TF-IDF; scale transparently into 0-100.
    raw_sem, sem_model_used, used_dense = _compute_semantic_similarity(resume_text, jd_text)
    sem_ceiling = 0.72 if used_dense else 0.45
    semantic_score = round(min(100.0, max(0.0, (raw_sem / sem_ceiling) * 100.0)), 2)

    raw_tfidf = _compute_tfidf_similarity(resume_text, jd_text)
    keyword_score = round(min(100.0, max(0.0, (raw_tfidf / 0.45) * 100.0)), 2)

    exp_score, exp_note = _score_experience_alignment(candidate, min_experience_years, education_requirements)

    weights = {
        "required": 0.40,
        "semantic": 0.25,
        "keyword": 0.15,
        "preferred": 0.10,
        "experience": 0.10,
    }
    overall = round(
        required_score * weights["required"]
        + semantic_score * weights["semantic"]
        + keyword_score * weights["keyword"]
        + preferred_score * weights["preferred"]
        + exp_score * weights["experience"],
        2,
    )

    components = [
        ScoreComponent(
            name="Required Skills Coverage",
            weight=weights["required"],
            raw_score=required_score,
            weighted_contribution=round(required_score * weights["required"], 2),
            explanation="Full credit (1.0) for matched required skills, half credit (0.5) for partial adjacent skills.",
        ),
        ScoreComponent(
            name="Semantic Alignment",
            weight=weights["semantic"],
            raw_score=semantic_score,
            weighted_contribution=round(semantic_score * weights["semantic"], 2),
            explanation=f"Contextual vector similarity computed using {sem_model_used} (raw cosine: {raw_sem:.3f}).",
        ),
        ScoreComponent(
            name="Keyword & Domain Overlap (TF-IDF)",
            weight=weights["keyword"],
            raw_score=keyword_score,
            weighted_contribution=round(keyword_score * weights["keyword"], 2),
            explanation=f"Unigram/bigram TF-IDF cosine similarity via scikit-learn (raw cosine: {raw_tfidf:.3f}).",
        ),
        ScoreComponent(
            name="Preferred & Soft Skills",
            weight=weights["preferred"],
            raw_score=preferred_score,
            weighted_contribution=round(preferred_score * weights["preferred"], 2),
            explanation="Coverage of preferred technical qualifications and emphasized soft skills.",
        ),
        ScoreComponent(
            name="Experience & Education Alignment",
            weight=weights["experience"],
            raw_score=exp_score,
            weighted_contribution=round(exp_score * weights["experience"], 2),
            explanation=exp_note,
        ),
    ]

    breakdown = ScoreBreakdown(
        formula_description=(
            "Overall Score = 0.40*(Required Skills) + 0.25*(Semantic Similarity) + "
            "0.15*(TF-IDF Keyword Overlap) + 0.10*(Preferred & Soft Skills) + 0.10*(Experience & Education)"
        ),
        components=components,
        disclaimer=(
            "This score measures textual, skill-taxonomy, and semantic alignment to help you tailor your resume. "
            "It does not predict hiring outcomes or guarantee automated screening (ATS) acceptance."
        ),
    )

    jd_slugs = {req.slug for req in all_jd_reqs}
    resume_extra = [s for s in extracted_skills if s.slug not in jd_slugs]

    suggestions = _generate_suggestions(
        candidate=candidate,
        resume_text=resume_text,
        missing_skills=missing_skills,
        partial_skills=partial_skills,
        keyword_score=keyword_score,
    )

    summary_narrative = (
        f"Overall alignment score is {overall:.1f}%. Out of {len(all_jd_reqs)} extracted job requirements, "
        f"{len(matched_skills)} matched directly with resume evidence, {len(partial_skills)} showed partial/adjacent "
        f"alignment, and {len(missing_skills)} had no detected evidence."
    )

    return MatchEvaluationResult(
        overall_score=overall,
        required_skill_score=required_score,
        preferred_skill_score=preferred_score,
        semantic_similarity_score=semantic_score,
        keyword_tfidf_score=keyword_score,
        experience_alignment_score=exp_score,
        score_breakdown=breakdown,
        matched_skills=matched_skills,
        partial_skills=partial_skills,
        missing_skills=missing_skills,
        resume_extra_skills=resume_extra,
        evidence_highlights=evidence_highlights[:12],
        improvement_suggestions=suggestions,
        summary_narrative=summary_narrative,
        model_metadata={
            "semantic_model": sem_model_used,
            "raw_semantic_cosine": round(raw_sem, 4),
            "raw_tfidf_cosine": round(raw_tfidf, 4),
            "taxonomy_version": "esco-aligned-v1",
        },
    )
