"""Explainable multi-signal skill extraction with page, section, and snippet provenance."""

from __future__ import annotations

from collections import defaultdict
import re
from typing import Dict, List

from app.schemas import ExtractedSkill, SkillEvidence
from app.services.candidate_parser import TextSegment, get_spacy_nlp
from app.services.taxonomy import TaxonomyEntry, load_taxonomy


SECTION_WEIGHT = {
    "Experience": 0.04,
    "Projects": 0.03,
    "Certifications": 0.03,
    "Skills": 0.02,
    "Summary": 0.02,
    "Education": 0.01,
    "Header": 0.0,
}


def _clip_snippet(text: str, start: int, end: int, window: int = 120) -> str:
    """Return a clean, readable excerpt centered around a skill match."""
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= 220:
        return clean
    left = max(0, start - window // 2)
    right = min(len(clean), end + window // 2)
    prefix = "..." if left > 0 else ""
    suffix = "..." if right < len(clean) else ""
    return f"{prefix}{clean[left:right].strip()}{suffix}"


def extract_skills_with_evidence(segments: List[TextSegment]) -> List[ExtractedSkill]:
    """Extract skills grounded in the controlled taxonomy with exact resume evidence."""
    entries = load_taxonomy()
    nlp = get_spacy_nlp()

    evidence_map: Dict[str, List[SkillEvidence]] = defaultdict(list)
    entry_map: Dict[str, TaxonomyEntry] = {entry.slug: entry for entry in entries}
    seen_snippets: set[tuple[str, int, str]] = set()

    for seg in segments:
        text = seg.text
        if not text:
            continue

        for entry in entries:
            matched_for_segment = False
            for alias, pattern in entry.compiled_patterns:
                m = pattern.search(text)
                if not m:
                    continue
                is_exact = alias.lower() == entry.canonical_name.lower()
                method = "exact" if is_exact else "alias"
                base_conf = 0.94 if is_exact else 0.88
                conf = min(0.99, round(base_conf + SECTION_WEIGHT.get(seg.section, 0.01), 2))
                snippet = _clip_snippet(text, m.start(), m.end())
                dedup_key = (entry.slug, seg.page, snippet)
                if dedup_key not in seen_snippets:
                    seen_snippets.add(dedup_key)
                    evidence_map[entry.slug].append(
                        SkillEvidence(
                            page=seg.page,
                            section=seg.section,
                            snippet=snippet,
                            matched_term=m.group(0),
                            match_method=method,
                            confidence=conf,
                        )
                    )
                matched_for_segment = True
                break

            # Secondary spaCy lemmatized noun-chunk check for multi-word skills
            if not matched_for_segment and "lemmatizer" in nlp.pipe_names and len(text) <= 400:
                doc = nlp(text)
                lemmas = " ".join(tok.lemma_.lower() for tok in doc if not tok.is_space)
                canonical_lower = entry.canonical_name.lower()
                if len(canonical_lower) >= 6 and canonical_lower in lemmas:
                    snippet = _clip_snippet(text, 0, min(len(text), 80))
                    dedup_key = (entry.slug, seg.page, snippet)
                    if dedup_key not in seen_snippets:
                        seen_snippets.add(dedup_key)
                        evidence_map[entry.slug].append(
                            SkillEvidence(
                                page=seg.page,
                                section=seg.section,
                                snippet=snippet,
                                matched_term=entry.canonical_name,
                                match_method="spacy_ner",
                                confidence=0.83,
                            )
                        )

    results: List[ExtractedSkill] = []
    for slug, ev_list in evidence_map.items():
        entry = entry_map[slug]
        # Higher confidence when backed by multiple sections/occurrences
        max_ev_conf = max(ev.confidence for ev in ev_list)
        occurrence_bonus = min(0.05, 0.02 * (len(ev_list) - 1))
        overall_conf = min(0.99, round(max_ev_conf + occurrence_bonus, 2))
        results.append(
            ExtractedSkill(
                canonical_name=entry.canonical_name,
                slug=entry.slug,
                category=entry.category,  # type: ignore[arg-type]
                subcategory=entry.subcategory,
                esco_uri=entry.esco_uri,
                confidence=overall_conf,
                evidence=ev_list[:5],
            )
        )

    results.sort(key=lambda s: (-s.confidence, s.category, s.canonical_name.lower()))
    return results
