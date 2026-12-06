"""Authentication endpoints supporting Supabase Auth and Local Dev fallback."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth import get_current_user, login_user, signup_user
from app.config import Settings, get_settings
from app.db import get_db
from app.schemas import AuthResponse, LoginRequest, SignUpRequest, UserProfileOut


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    payload: SignUpRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    return await signup_user(payload, db, settings)


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthResponse:
    return await login_user(payload, db, settings)


@router.get("/me", response_model=UserProfileOut)
async def me(current_user: Annotated[UserProfileOut, Depends(get_current_user)]) -> UserProfileOut:
    return current_user
