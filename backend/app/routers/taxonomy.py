"""Controlled ESCO-aligned skill taxonomy read endpoints."""

from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import SkillTaxonomyRecord
from app.schemas import TaxonomySkillOut


router = APIRouter(prefix="/api/taxonomy", tags=["taxonomy"])


@router.get("", response_model=List[TaxonomySkillOut])
def list_taxonomy_skills(
    db: Annotated[Session, Depends(get_db)],
    category: str | None = Query(default=None),
) -> List[TaxonomySkillOut]:
    stmt = select(SkillTaxonomyRecord).order_by(SkillTaxonomyRecord.category, SkillTaxonomyRecord.canonical_name)
    if category:
        stmt = stmt.where(SkillTaxonomyRecord.category == category)
    rows = db.scalars(stmt).all()
    return [TaxonomySkillOut.model_validate(row) for row in rows]
