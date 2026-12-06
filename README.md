# AI-Powered Resume Analyzer with Explainable Skill Extraction and Intelligent Job Matching

A full-stack, evidence-based career analytics web application built as a **B.Tech Information Technology Major Project**. It allows students, fresh graduates, and job seekers to upload PDF resumes, extract structured candidate information and ESCO-aligned skills with exact page/section/snippet evidence, analyze job descriptions, compute transparent weighted match scores, inspect missing and partially matched skills, review actionable improvement suggestions, and download **PDF, Markdown, or JSON** reports.

> **Ethical Scope Notice:** This system measures textual, skill-taxonomy, and semantic alignment to help users improve their resumes. It does **not** predict hiring outcomes or guarantee automated tracking system (ATS) acceptance.

---

## Architecture Overview

```text
Browser
  ↓
Next.js 15 + TypeScript (App Router, Tailwind CSS, Accessible UI)
  ↓  (Bearer JWT + REST / Multipart Upload)
Python FastAPI Backend (Authoritative NLP, Matching, Scoring & Report Generation)
  ↓
Supabase PostgreSQL (Migrations, Constraints, Indexes, Row Level Security)
  ↳ Local SQLite + Local Dev JWT fallback when Supabase env vars are omitted
```

### Key Features

1. **PDF Resume Upload & Validation** (`backend/app/services/pdf_extractor.py`):
   - Validates `.pdf` extension, `%PDF-` magic signature, encrypted PDFs, and 10 MB upload limit.
   - Extracts reading-order text per page using **PyMuPDF**.
   - Detects scanned/image-only PDFs and invokes **Tesseract OCR** fallback when available, or returns a clear diagnostic warning.
2. **Candidate & Section Parsing** (`backend/app/services/candidate_parser.py`):
   - Segments resumes into `Summary`, `Skills`, `Experience`, `Projects`, `Education`, and `Certifications`.
   - Extracts name, email, phone, location, links, education entries, work highlights, and estimated years of experience using **spaCy (`en_core_web_sm`)** and structured heuristics.
3. **Explainable ESCO-Aligned Skill Extraction** (`backend/app/services/skill_extractor.py`, `backend/app/data/skill_taxonomy.json`):
   - Maps technical, tool, domain, certification, and soft skills to a controlled ESCO-aligned skill taxonomy.
   - Records verbatim text snippets, section names, page numbers, match method (`exact`, `alias`, `spacy_ner`), and confidence scores for every extracted skill.
4. **Job Description Analyzer** (`backend/app/services/jd_analyzer.py`):
   - Distinguishes **required**, **preferred**, and **soft** skills using section headers and contextual cues (`preferred`, `nice to have`, `bonus`, `plus`), along with minimum years of experience and education requirements.
5. **Hybrid Explainable Matching & Scoring** (`backend/app/services/matcher.py`):
   - Transparent formula:

     $$
     \text{Overall Score} = 0.40(\text{Required Skills}) + 0.25(\text{Semantic Similarity}) + 0.15(\text{TF-IDF Keyword Overlap}) + 0.10(\text{Preferred and Soft Skills}) + 0.10(\text{Experience and Education})
     $$
   - Uses **Sentence Transformers (`all-MiniLM-L6-v2`)** for semantic similarity (with automatic TF-IDF cosine fallback if embeddings are disabled/offline) and **scikit-learn `TfidfVectorizer`** for lexical overlap.
   - Flags **Matched**, **Partial** (adjacent/related taxonomy or semantic matches), and **Missing** skills with explanations and actionable resume improvement suggestions.
6. **Downloadable Reports** (`backend/app/services/report_generator.py`):
   - Export any saved analysis as a formatted **PDF** (ReportLab), **Markdown**, or **JSON** file.
7. **Authentication & Data Isolation** (`backend/app/auth.py`, `supabase/migrations/`):
   - Integrates with **Supabase Auth** and **Supabase PostgreSQL Row Level Security (RLS)** in production.
   - Includes a **Local Dev JWT + SQLite** fallback mode so the entire stack runs and passes tests locally without requiring cloud credentials first.

---

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── data/skill_taxonomy.json
│   │   ├── routers/{auth,analyses,health,jobs,resumes,taxonomy}.py
│   │   ├── services/{candidate_parser,jd_analyzer,matcher,pdf_extractor,report_generator,skill_extractor,taxonomy}.py
│   │   ├── auth.py
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/{page,auth/page,dashboard/page,analyses/[id]/page,taxonomy/page}.tsx
│   │   ├── components/{AuthProvider,Navbar,ScoreRing}.tsx
│   │   └── lib/{api,types}.ts
│   └── package.json
├── supabase/
│   ├── config.toml
│   └── migrations/
│       ├── 202612030001_initial_schema.sql
│       └── 202612030002_seed_skill_taxonomy.sql
├── docs/ARCHITECTURE.md
├── scripts/start-dev.ps1
└── .env.example
```

---

## Setup & Running Locally

### 1. Configure Environment Variables

Copy `.env.example` to `.env` (for the backend) and `frontend/.env.local.example` to `frontend/.env.local`:

- **Out-of-the-box Local Dev Mode:** Leave `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_JWT_SECRET` empty. FastAPI automatically creates `backend/data/resume_analyzer_dev.db`, seeds the ESCO skill taxonomy, and uses signed local JWT auth.
- **Production Supabase Mode:** Apply the SQL migrations in `supabase/migrations/` to your Supabase project and populate `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_JWT_SECRET` in `.env`.

### 2. Backend Setup (FastAPI)

```powershell
uv venv backend\.venv --python 3.11
uv pip install -r backend\requirements.txt --python backend\.venv\Scripts\python.exe
backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

### 3. Frontend Setup (Next.js + TypeScript)

```powershell
cd frontend
npm install
npm run dev
```

Or run both together on Windows with:

```powershell
.\scripts\start-dev.ps1
```

Then open **http://localhost:3000**.

---

## Verification & Tests

Run backend unit & API integration tests:

```powershell
backend\.venv\Scripts\pytest.exe backend\tests -v
```

Run frontend TypeScript type-check & production build:

```powershell
cd frontend
npx tsc --noEmit
npm run build
```
