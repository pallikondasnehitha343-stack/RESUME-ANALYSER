"""Health and diagnostics endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.models import SkillTaxonomyRecord
from app.schemas import HealthOut
from app.services.candidate_parser import get_spacy_nlp


router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthOut)
def health_check(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthOut:
    nlp = get_spacy_nlp()
    spacy_loaded = "ner" in nlp.pipe_names
    taxonomy_count = db.scalar(select(func.count()).select_from(SkillTaxonomyRecord)) or 0
    return HealthOut(
        status="ok",
        database_mode="supabase_postgres" if settings.is_postgres else "sqlite_dev_fallback",
        auth_mode="supabase" if settings.is_supabase_auth_enabled else "local_dev_fallback",
        spacy_model_loaded=spacy_loaded,
        semantic_embeddings_enabled=settings.enable_semantic_embeddings,
        taxonomy_skill_count=int(taxonomy_count),
    )
