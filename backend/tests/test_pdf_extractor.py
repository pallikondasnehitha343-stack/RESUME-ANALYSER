"""Tests for PDF validation and layout-aware text extraction."""

from __future__ import annotations

import pytest

from app.services.pdf_extractor import PdfValidationError, extract_pdf_text
from tests.conftest import make_sample_resume_pdf


def test_extract_valid_multipage_pdf():
    pdf_bytes = make_sample_resume_pdf(
        [
            "Aarav Sharma\naarav@example.com | +91-9876543210\nSummary\nFinal year B.Tech IT student.",
            "Projects\nBuilt an NLP Resume Analyzer with Python, FastAPI, and PostgreSQL.",
        ]
    )
    res = extract_pdf_text("aarav_resume.pdf", pdf_bytes)
    assert res.page_count == 2
    assert res.extraction_method == "pymupdf"
    assert res.ocr_used is False
    assert "Aarav Sharma" in res.pages[0].text
    assert "FastAPI" in res.pages[1].text


def test_reject_non_pdf_extension():
    with pytest.raises(PdfValidationError, match="Only PDF"):
        extract_pdf_text("resume.docx", b"%PDF-1.4 fake content")


def test_reject_invalid_magic_bytes():
    with pytest.raises(PdfValidationError, match="Invalid file signature"):
        extract_pdf_text("resume.pdf", b"This is plain text disguised as PDF")


def test_reject_oversized_pdf():
    pdf_bytes = make_sample_resume_pdf(["Hello World " * 20])
    with pytest.raises(PdfValidationError, match="size limit"):
        extract_pdf_text("big.pdf", pdf_bytes, max_size_bytes=100)
