"""Controlled ESCO-aligned skill taxonomy loader and pattern index."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import re
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SkillTaxonomyRecord


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "skill_taxonomy.json"


@dataclass(frozen=True)
class TaxonomyEntry:
    canonical_name: str
    slug: str
    esco_uri: str | None
    category: str
    subcategory: str
    aliases: tuple[str, ...]
    description: str
    compiled_patterns: tuple[tuple[str, re.Pattern[str]], ...]


def _compile_term_pattern(term: str) -> re.Pattern[str]:
    """Build a safe boundary-aware regex handling tokens like C++, C#, .NET, Next.js."""
    escaped = re.escape(term.strip())
    # Allow flexible whitespace or hyphen/slash separators inside multi-word aliases
    escaped = escaped.replace(r"\ ", r"[\s\-]+")
    return re.compile(rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])", re.IGNORECASE)


@lru_cache(maxsize=1)
def load_taxonomy() -> List[TaxonomyEntry]:
    """Load the controlled skill taxonomy from disk and compile regex matchers."""
    raw_items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    entries: List[TaxonomyEntry] = []
    for item in raw_items:
        aliases = tuple(dict.fromkeys([item["canonical_name"], *item.get("aliases", [])]))
        patterns: list[tuple[str, re.Pattern[str]]] = []
        # Sort longest aliases first so specific forms match before short abbreviations
        for alias in sorted(aliases, key=len, reverse=True):
            if alias.strip():
                patterns.append((alias, _compile_term_pattern(alias)))
        entries.append(
            TaxonomyEntry(
                canonical_name=item["canonical_name"],
                slug=item["slug"],
                esco_uri=item.get("esco_uri"),
                category=item["category"],
                subcategory=item.get("subcategory", "general"),
                aliases=tuple(item.get("aliases", [])),
                description=item.get("description", ""),
                compiled_patterns=tuple(patterns),
            )
        )
    return entries


@lru_cache(maxsize=1)
def taxonomy_by_slug() -> Dict[str, TaxonomyEntry]:
    return {entry.slug: entry for entry in load_taxonomy()}


def sync_taxonomy_to_db(db: Session) -> int:
    """Ensure the skill_taxonomy table is populated with the controlled catalog."""
    entries = load_taxonomy()
    existing_slugs = set(db.scalars(select(SkillTaxonomyRecord.slug)).all())
    added = 0
    for entry in entries:
        if entry.slug not in existing_slugs:
            db.add(
                SkillTaxonomyRecord(
                    canonical_name=entry.canonical_name,
                    slug=entry.slug,
                    esco_uri=entry.esco_uri,
                    category=entry.category,
                    subcategory=entry.subcategory,
                    aliases=list(entry.aliases),
                    description=entry.description,
                )
            )
            added += 1
    if added:
        db.commit()
    return len(entries)
