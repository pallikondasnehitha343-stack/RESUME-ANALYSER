"""Authentication service supporting Supabase Auth and Local Dev JWT fallback."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated
import uuid

import bcrypt
import httpx
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.models import LocalUser, Profile
from app.schemas import AuthResponse, LoginRequest, SignUpRequest, UserProfileOut


bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def _create_local_jwt(user_id: str, email: str, full_name: str, settings: Settings) -> tuple[str, int]:
    expires_seconds = settings.access_token_expire_minutes * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "full_name": full_name,
        "role": "authenticated",
        "aud": "authenticated",
        "provider": "local",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_seconds)).timestamp()),
    }
    token = jwt.encode(payload, settings.local_auth_secret, algorithm="HS256")
    return token, expires_seconds


def _ensure_profile(db: Session, user_id: str, email: str, full_name: str) -> None:
    existing = db.get(Profile, user_id)
    if existing is None:
        profile = Profile(id=user_id, email=email, full_name=full_name)
        db.add(profile)
        db.commit()


async def signup_user(payload: SignUpRequest, db: Session, settings: Settings) -> AuthResponse:
    """Register a user via Supabase Auth or local dev fallback."""
    email_normalized = payload.email.strip().lower()

    if settings.is_supabase_auth_enabled:
        url = f"{settings.supabase_url.rstrip('/')}/auth/v1/signup"
        headers = {
            "apikey": settings.supabase_anon_key,
            "Content-Type": "application/json",
        }
        body = {
            "email": email_normalized,
            "password": payload.password,
            "data": {"full_name": payload.full_name.strip()},
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, headers=headers, json=body)
        if resp.status_code >= 400:
            detail = resp.json().get("msg") or resp.json().get("error_description") or "Supabase sign-up failed."
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
        data = resp.json()
        user_obj = data.get("user") or {}
        access_token = data.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_202_ACCEPTED,
                detail="Account created. Please confirm your email in Supabase before signing in.",
            )
        user_id = user_obj.get("id", "")
        full_name = (user_obj.get("user_metadata") or {}).get("full_name", payload.full_name.strip())
        _ensure_profile(db, user_id, email_normalized, full_name)
        return AuthResponse(
            access_token=access_token,
            expires_in=int(data.get("expires_in", 3600)),
            user=UserProfileOut(id=user_id, email=email_normalized, full_name=full_name, auth_mode="supabase"),
        )

    if not settings.allow_local_dev_auth:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is not configured.",
        )

    existing = db.scalar(select(LocalUser).where(LocalUser.email == email_normalized))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user_id = str(uuid.uuid4())
    user = LocalUser(
        id=user_id,
        email=email_normalized,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    _ensure_profile(db, user_id, email_normalized, user.full_name)

    token, expires_in = _create_local_jwt(user.id, user.email, user.full_name, settings)
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserProfileOut(id=user.id, email=user.email, full_name=user.full_name, auth_mode="local"),
    )


async def login_user(payload: LoginRequest, db: Session, settings: Settings) -> AuthResponse:
    """Authenticate a user via Supabase Auth or local dev fallback."""
    email_normalized = payload.email.strip().lower()

    if settings.is_supabase_auth_enabled:
        url = f"{settings.supabase_url.rstrip('/')}/auth/v1/token?grant_type=password"
        headers = {
            "apikey": settings.supabase_anon_key,
            "Content-Type": "application/json",
        }
        body = {"email": email_normalized, "password": payload.password}
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, headers=headers, json=body)
        if resp.status_code >= 400:
            detail = resp.json().get("error_description") or resp.json().get("msg") or "Invalid email or password."
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)
        data = resp.json()
        user_obj = data.get("user") or {}
        user_id = user_obj.get("id", "")
        full_name = (user_obj.get("user_metadata") or {}).get("full_name", "")
        _ensure_profile(db, user_id, email_normalized, full_name)
        return AuthResponse(
            access_token=data["access_token"],
            expires_in=int(data.get("expires_in", 3600)),
            user=UserProfileOut(id=user_id, email=email_normalized, full_name=full_name, auth_mode="supabase"),
        )

    if not settings.allow_local_dev_auth:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is not configured.",
        )

    user = db.scalar(select(LocalUser).where(LocalUser.email == email_normalized))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    _ensure_profile(db, user.id, user.email, user.full_name)
    token, expires_in = _create_local_jwt(user.id, user.email, user.full_name, settings)
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserProfileOut(id=user.id, email=user.email, full_name=user.full_name, auth_mode="local"),
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> UserProfileOut:
    """FastAPI dependency returning the authenticated user from a Bearer JWT."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    if settings.is_supabase_auth_enabled:
        # Prefer fast local verification when SUPABASE_JWT_SECRET is provided
        if settings.supabase_jwt_secret.strip():
            try:
                claims = jwt.decode(
                    token,
                    settings.supabase_jwt_secret.strip(),
                    algorithms=["HS256"],
                    audience="authenticated",
                )
                user_id = claims.get("sub")
                email = claims.get("email", "")
                full_name = (claims.get("user_metadata") or {}).get("full_name", "")
                if not user_id:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")
                return UserProfileOut(id=user_id, email=email, full_name=full_name, auth_mode="supabase")
            except jwt.InvalidAlgorithmError:
                # Asymmetric Supabase signing keys (e.g., ES256/RS256): verify via GoTrue /auth/v1/user below.
                pass
            except jwt.PyJWTError as exc:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired authentication token.",
                ) from exc

        # Otherwise verify via Supabase GoTrue /auth/v1/user
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
                headers={
                    "apikey": settings.supabase_anon_key,
                    "Authorization": f"Bearer {token}",
                },
            )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Supabase session.",
            )
        user_obj = resp.json()
        return UserProfileOut(
            id=user_obj["id"],
            email=user_obj.get("email", ""),
            full_name=(user_obj.get("user_metadata") or {}).get("full_name", ""),
            auth_mode="supabase",
        )

    if not settings.allow_local_dev_auth:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is not configured.",
        )

    try:
        claims = jwt.decode(
            token,
            settings.local_auth_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    user_id = claims.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token.")
    user = db.get(LocalUser, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account no longer exists.")

    return UserProfileOut(id=user.id, email=user.email, full_name=user.full_name, auth_mode="local")
