"""End-to-end FastAPI integration tests covering auth, isolation, analysis, and report downloads."""

from __future__ import annotations

from tests.conftest import make_sample_resume_pdf


def _signup_and_get_headers(client, email: str, password: str = "StrongPass123!") -> dict[str, str]:
    resp = client.post(
        "/api/auth/signup",
        json={"email": email, "password": password, "full_name": "Test Candidate"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_full_authenticated_workflow_and_user_isolation(test_client):
    # Health & taxonomy accessible
    health = test_client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["taxonomy_skill_count"] >= 50

    # Protected endpoints require authentication
    unauth = test_client.get("/api/resumes")
    assert unauth.status_code == 401

    headers_a = _signup_and_get_headers(test_client, "alice@example.com")
    headers_b = _signup_and_get_headers(test_client, "bob@example.com")

    # Upload resume as Alice
    pdf_bytes = make_sample_resume_pdf(
        [
            "Alice Verma\nalice@example.com\nSkills\nPython, FastAPI, PostgreSQL, React, TypeScript, Docker\n"
            "Experience\nSoftware Intern (2024 - 2025)\n- Built APIs with FastAPI and PostgreSQL handling 500+ requests."
        ]
    )
    upload_resp = test_client.post(
        "/api/resumes/upload",
        headers=headers_a,
        files={"file": ("alice_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    resume_id = upload_resp.json()["id"]

    # Create job description as Alice
    job_resp = test_client.post(
        "/api/jobs",
        headers=headers_a,
        json={
            "title": "Backend Python Developer",
            "company": "Acme Tech",
            "raw_text": (
                "Requirements: Python, FastAPI, PostgreSQL, REST APIs, Automated Testing (pytest). "
                "Preferred: Kubernetes, AWS, Communication."
            ),
        },
    )
    assert job_resp.status_code == 201, job_resp.text
    job_id = job_resp.json()["id"]

    # Run analysis as Alice
    analysis_resp = test_client.post(
        "/api/analyses",
        headers=headers_a,
        json={"resume_id": resume_id, "job_description_id": job_id},
    )
    assert analysis_resp.status_code == 201, analysis_resp.text
    analysis = analysis_resp.json()
    analysis_id = analysis["id"]
    assert analysis["overall_score"] > 30.0
    assert len(analysis["matched_skills"]) >= 3

    # Download PDF, Markdown, and JSON reports
    pdf_report = test_client.get(f"/api/analyses/{analysis_id}/report?format=pdf", headers=headers_a)
    assert pdf_report.status_code == 200
    assert pdf_report.headers["content-type"] == "application/pdf"
    assert pdf_report.content.startswith(b"%PDF-")

    md_report = test_client.get(f"/api/analyses/{analysis_id}/report?format=markdown", headers=headers_a)
    assert md_report.status_code == 200
    assert "Overall Match Score" in md_report.text

    json_report = test_client.get(f"/api/analyses/{analysis_id}/report?format=json", headers=headers_a)
    assert json_report.status_code == 200
    assert json_report.json()["id"] == analysis_id

    # Bob cannot access Alice's resume, job, or analysis (strict isolation)
    assert test_client.get(f"/api/resumes/{resume_id}", headers=headers_b).status_code == 404
    assert test_client.get(f"/api/jobs/{job_id}", headers=headers_b).status_code == 404
    assert test_client.get(f"/api/analyses/{analysis_id}", headers=headers_b).status_code == 404
    assert test_client.get(f"/api/analyses/{analysis_id}/report?format=pdf", headers=headers_b).status_code == 404

    # Sample resume generator works for authenticated users
    sample_resp = test_client.post("/api/resumes/sample", headers=headers_b)
    assert sample_resp.status_code == 201, sample_resp.text
    assert len(sample_resp.json()["extracted_skills"]) >= 8
