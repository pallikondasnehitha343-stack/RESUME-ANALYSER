"""Layout-aware PDF text extraction with optional OCR fallback diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import shutil
from typing import List

import pymupdf


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    char_count: int
    image_count: int
    used_ocr: bool = False


@dataclass
class PdfExtractionResult:
    filename: str
    file_size_bytes: int
    file_sha256: str
    page_count: int
    extraction_method: str
    ocr_used: bool
    warnings: List[str]
    pages: List[ExtractedPage]
    full_text: str


class PdfValidationError(ValueError):
    """Raised when an uploaded file fails PDF safety or structural validation."""


def validate_pdf_bytes(filename: str, content: bytes, max_size_bytes: int) -> None:
    """Validate uploaded PDF filename, magic header, size, and readability."""
    if not filename or not filename.lower().endswith(".pdf"):
        raise PdfValidationError("Only PDF (.pdf) files are accepted.")

    if not content:
        raise PdfValidationError("The uploaded PDF file is empty.")

    if len(content) > max_size_bytes:
        limit_mb = max_size_bytes // (1024 * 1024)
        raise PdfValidationError(f"File exceeds the {limit_mb} MB upload size limit.")

    if not content.lstrip().startswith(b"%PDF-"):
        raise PdfValidationError("Invalid file signature. Please upload a valid PDF document.")


def _try_ocr_page(page: pymupdf.Page) -> str | None:
    """Run Tesseract OCR on a rendered PDF page only when Tesseract binary exists."""
    if shutil.which("tesseract") is None:
        return None
    try:
        import io
        from PIL import Image
        import pytesseract

        pix = page.get_pixmap(dpi=220)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        text = pytesseract.image_to_string(image)
        return text.strip()
    except Exception:
        return None


def extract_pdf_text(filename: str, content: bytes, max_size_bytes: int = 10 * 1024 * 1024) -> PdfExtractionResult:
    """Extract page-by-page text from a PDF using PyMuPDF, with OCR detection."""
    validate_pdf_bytes(filename, content, max_size_bytes)

    file_sha256 = hashlib.sha256(content).hexdigest()
    warnings: List[str] = []

    try:
        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise PdfValidationError(f"Unable to parse PDF document: {exc}") from exc

    if doc.needs_pass:
        doc.close()
        raise PdfValidationError("Password-protected PDFs are not supported. Please upload an unlocked PDF.")

    page_count = doc.page_count
    if page_count == 0:
        doc.close()
        raise PdfValidationError("The PDF document contains zero pages.")

    pages: List[ExtractedPage] = []
    ocr_used = False
    scanned_pages_without_ocr: List[int] = []

    try:
        for idx in range(page_count):
            page = doc.load_page(idx)
            page_num = idx + 1
            # Extract blocks sorted visually top-to-bottom, left-to-right
            blocks = page.get_text("blocks")
            text_blocks = [b for b in blocks if len(b) >= 5 and isinstance(b[4], str) and b[4].strip()]
            text_blocks.sort(key=lambda b: (round(b[1] / 12.0), b[0]))
            page_text = "\n".join(b[4].strip() for b in text_blocks).strip()

            images = page.get_images(full=True)
            page_ocr = False

            # Check if page looks scanned (minimal selectable text + embedded image)
            if len(page_text) < 60 and len(images) > 0:
                ocr_text = _try_ocr_page(page)
                if ocr_text and len(ocr_text) > len(page_text):
                    page_text = ocr_text
                    page_ocr = True
                    ocr_used = True
                else:
                    scanned_pages_without_ocr.append(page_num)

            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    text=page_text,
                    char_count=len(page_text),
                    image_count=len(images),
                    used_ocr=page_ocr,
                )
            )
    finally:
        doc.close()

    full_text = "\n\n".join(p.text for p in pages if p.text).strip()

    if scanned_pages_without_ocr:
        pages_str = ", ".join(str(p) for p in scanned_pages_without_ocr)
        if shutil.which("tesseract") is None:
            warnings.append(
                f"Page(s) {pages_str} appear image-based or scanned with minimal selectable text; "
                "Tesseract OCR is not installed in this environment, so OCR fallback could not run."
            )
        else:
            warnings.append(
                f"Page(s) {pages_str} had minimal extractable text even after OCR inspection."
            )

    if len(full_text) < 40:
        raise PdfValidationError(
            "Could not extract meaningful text from this PDF. If it is a scanned image PDF, "
            "please export a text-based PDF or enable Tesseract OCR on the server."
        )

    if ocr_used and any(not p.used_ocr and p.char_count > 0 for p in pages):
        method = "hybrid"
    elif ocr_used:
        method = "ocr_tesseract"
    else:
        method = "pymupdf"

    return PdfExtractionResult(
        filename=filename,
        file_size_bytes=len(content),
        file_sha256=file_sha256,
        page_count=page_count,
        extraction_method=method,
        ocr_used=ocr_used,
        warnings=warnings,
        pages=pages,
        full_text=full_text,
    )
