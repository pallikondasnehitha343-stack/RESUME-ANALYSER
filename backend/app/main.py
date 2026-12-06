"""FastAPI application entrypoint, middleware, and lifecycle management."""

from __future__ import annotations

from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app import db as db_module
from app.config import get_settings
from app.routers import analyses, auth, health, jobs, resumes, taxonomy
from app.services.candidate_parser import get_spacy_nlp
from app.services.matcher import _load_embedding_model
from app.services.taxonomy import sync_taxonomy_to_db


def _warmup_nlp_models() -> None:
    get_spacy_nlp()
    _load_embedding_model()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db_module.init_db()
    with db_module.SessionLocal() as db:
        sync_taxonomy_to_db(db)
    threading.Thread(target=_warmup_nlp_models, daemon=True).start()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Authoritative FastAPI backend for AI-Powered Resume Analysis with "
            "explainable ESCO-aligned skill extraction and intelligent job matching."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(taxonomy.router)
    app.include_router(resumes.router)
    app.include_router(jobs.router)
    app.include_router(analyses.router)

    return app


app = create_app()
