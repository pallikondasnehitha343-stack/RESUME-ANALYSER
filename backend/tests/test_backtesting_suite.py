"""Comprehensive functional backtesting suite across candidate personas, job matches, and security checks."""

from __future__ import annotations

import pymupdf

from tests.conftest import make_sample_resume_pdf


def _auth_headers(client, email: str, name: str = "Backtest User") -> dict[str, str]:
    resp = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "Password123!", "full_name": name},
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_scanned_image_only_pdf() -> bytes:
    """Create a PDF containing only an embedded raster image and zero selectable text."""
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=400)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100), False)
    pix.clear_with(240)
    page.insert_image(pymupdf.Rect(50, 50, 250, 250), pixmap=pix)
    raw = doc.tobytes()
    doc.close()
    return raw


def _make_encrypted_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Encrypted resume content")
    raw = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="secret", owner_pw="owner")
    doc.close()
    return raw


def test_backtest_ranking_calibration_strong_partial_mismatch(test_client):
    """Verify monotonic scoring calibration: Strong Fit > Partial Fit > Domain Mismatch."""
    headers = _auth_headers(test_client, "calibration@example.com")

    target_jd = test_client.post(
        "/api/jobs",
        headers=headers,
        json={
            "title": "Senior Backend Python & Cloud Engineer",
            "company": "CloudScale AI",
            "raw_text": (
                "Requirements:\n"
                "- 3+ years of experience building REST APIs with Python, FastAPI, PostgreSQL, and Docker.\n"
                "- Experience with Automated Testing (pytest) and TypeScript.\n"
                "- Bachelor's degree in Computer Science or Information Technology.\n"
                "Preferred:\n"
                "- Experience with Kubernetes and Amazon Web Services (AWS) is a plus.\n"
                "- Strong Communication and Problem Solving skills."
            ),
        },
    ).json()

    # 1. Strong fit candidate (with Month Year - Month Year date ranges!)
    strong_pdf = make_sample_resume_pdf(
        [
            "Ananya Rao\nananya@example.com | +91 98111 22334 | Hyderabad\n"
            "github.com/ananyarao | linkedin.com/in/ananyarao\n\n"
            "Summary\nBackend engineer specializing in Python, FastAPI, PostgreSQL, and cloud systems.\n\n"
            "Technical Skills\nPython, FastAPI, PostgreSQL, Docker, Kubernetes, AWS, TypeScript, REST APIs, pytest, Git\n\n"
            "Experience\nBackend Engineer - FinCore Systems (Jan 2022 - Present)\n"
            "- Built FastAPI REST APIs and PostgreSQL schemas handling 25,000+ daily requests with 99.9% uptime.\n"
            "- Deployed Docker and Kubernetes workloads on AWS with automated pytest CI/CD checks.\n"
            "- Demonstrated strong Problem Solving and Communication across sprint teams.\n\n"
            "Education\nB.Tech in Information Technology (2017 - 2021)"
        ]
    )

    # 2. Partial/adjacent fit candidate (Django/MySQL/JavaScript instead of FastAPI/PostgreSQL/TypeScript)
    partial_pdf = make_sample_resume_pdf(
        [
            "Kabir Mehta\nkabir@example.com | +91 98222 33445\n\n"
            "Skills & Technologies\nPython, Django, MySQL, JavaScript, Docker, Git\n\n"
            "Work History\nJunior Developer - WebWorks (May 2023 - Aug 2024)\n"
            "- Developed Django web modules backed by MySQL and Docker containers.\n\n"
            "Education\nB.Tech in Computer Science (2019 - 2023)"
        ]
    )

    # 3. Domain mismatch candidate (UI/UX designer)
    mismatch_pdf = make_sample_resume_pdf(
        [
            "Neha Kapoor\nneha.design@example.com\n\n"
            "Summary\nProduct & Visual Designer focused on wireframing and user research.\n\n"
            "Core Skills\nFigma, UI/UX Design, Prototyping, HTML5, CSS3, Communication\n\n"
            "Experience\nUI Designer - Creative Studio (Jan 2024 - Dec 2024)\n"
            "- Created responsive design systems and interactive prototypes in Figma."
        ]
    )

    strong_res = test_client.post(
        "/api/resumes/upload", headers=headers, files={"file": ("strong.pdf", strong_pdf, "application/pdf")}
    ).json()
    partial_res = test_client.post(
        "/api/resumes/upload", headers=headers, files={"file": ("partial.pdf", partial_pdf, "application/pdf")}
    ).json()
    mismatch_res = test_client.post(
        "/api/resumes/upload", headers=headers, files={"file": ("mismatch.pdf", mismatch_pdf, "application/pdf")}
    ).json()

    # Check Month-Year date parsing on strong & partial resumes
    assert strong_res["parsed_candidate"]["estimated_years_experience"] >= 3.0
    assert partial_res["parsed_candidate"]["estimated_years_experience"] == 1.0

    a_strong = test_client.post(
        "/api/analyses", headers=headers, json={"resume_id": strong_res["id"], "job_description_id": target_jd["id"]}
    ).json()
    a_partial = test_client.post(
        "/api/analyses", headers=headers, json={"resume_id": partial_res["id"], "job_description_id": target_jd["id"]}
    ).json()
    a_mismatch = test_client.post(
        "/api/analyses", headers=headers, json={"resume_id": mismatch_res["id"], "job_description_id": target_jd["id"]}
    ).json()

    assert a_strong["overall_score"] >= 75.0
    assert a_strong["overall_score"] > a_partial["overall_score"] > a_mismatch["overall_score"]
    assert a_mismatch["overall_score"] < 40.0

    # Verify adjacent partial skill matching on Kabir's resume
    partial_slugs = {item["slug"]: item for item in a_partial["partial_skills"]}
    assert "fastapi" in partial_slugs  # matched via Django
    assert "postgresql" in partial_slugs  # matched via MySQL
    assert "typescript" in partial_slugs  # matched via JavaScript
    assert "kubernetes" in partial_slugs  # matched via Docker


def test_backtest_pdf_security_and_edge_cases(test_client):
    """Verify rejection of encrypted, image-only scanned (without Tesseract), and malformed inputs."""
    headers = _auth_headers(test_client, "edge@example.com")

    # Encrypted PDF
    enc_resp = test_client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("locked.pdf", _make_encrypted_pdf(), "application/pdf")},
    )
    assert enc_resp.status_code == 400
    assert "password" in enc_resp.json()["detail"].lower()

    # Scanned image-only PDF with no selectable text
    scanned_resp = test_client.post(
        "/api/resumes/upload",
        headers=headers,
        files={"file": ("scanned.pdf", _make_scanned_image_only_pdf(), "application/pdf")},
    )
    assert scanned_resp.status_code == 400
    assert "scanned" in scanned_resp.json()["detail"].lower()

    # Short / empty job description validation
    bad_job = test_client.post(
        "/api/jobs",
        headers=headers,
        json={"title": "Dev", "raw_text": "Too short"},
    )
    assert bad_job.status_code == 422

    # Invalid bearer token rejected
    bad_auth = test_client.get("/api/resumes", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_auth.status_code == 401

    # CORS headers allow localhost:3000
    cors = test_client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors.status_code == 200
    assert cors.headers.get("access-control-allow-origin") == "http://localhost:3000"
