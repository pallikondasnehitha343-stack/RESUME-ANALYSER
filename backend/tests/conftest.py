"""Pytest fixtures for isolated backend API and NLP tests."""

from __future__ import annotations

import os
from pathlib import Path
import sys

import pymupdf
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def test_client(tmp_path: Path):
    db_file = tmp_path / "test_resume_analyzer.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    os.environ["SUPABASE_URL"] = ""
    os.environ["SUPABASE_ANON_KEY"] = ""
    os.environ["ALLOW_LOCAL_DEV_AUTH"] = "true"
    os.environ["ENABLE_SEMANTIC_EMBEDDINGS"] = "false"

    from app.config import get_settings
    from app import db as db_mod
    from app.main import create_app

    get_settings.cache_clear()
    db_mod.reset_engine()

    app = create_app()
    with TestClient(app) as client:
        yield client


def make_sample_resume_pdf(text_pages: list[str]) -> bytes:
    """Create a real multi-page PDF in memory using PyMuPDF."""
    doc = pymupdf.open()
    for page_text in text_pages:
        page = doc.new_page(width=612, height=792)
        y = 50
        for line in page_text.splitlines():
            page.insert_text((50, y), line, fontsize=10.5)
            y += 15
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
