# System Architecture & Technical Design

## 1. Authoritative Ownership Boundaries

| Layer | Technology | Responsibilities |
|---|---|---|
| Presentation | Next.js 15 (App Router) + TypeScript + Tailwind CSS | Accessible UI, PDF upload UX, form validation, skill evidence rendering, WAI-ARIA tabs, report export triggers |
| Application & NLP Engine | Python 3.11 + FastAPI + PyMuPDF + spaCy + Sentence Transformers + scikit-learn + ReportLab | PDF validation & extraction, section segmentation, taxonomy skill extraction, JD parsing, hybrid match scoring, improvement recommendations, PDF/MD/JSON generation, auth enforcement |
| Persistence & Security | Supabase PostgreSQL (with SQLite dev fallback) | Normalized tables (`profiles`, `skill_taxonomy`, `resumes`, `job_descriptions`, `resume_analyses`, `analysis_skill_matches`), constraints, indexes, and Row Level Security (`auth.uid() = user_id`) |

## 2. Explainable Skill Extraction Pipeline

1. **Layout-Ordered Extraction (`pdf_extractor.py`)**:
   - PyMuPDF reads text blocks per page sorted vertically (`round(y / 12)`) and horizontally (`x`) to handle multi-column layouts more cleanly than naive text dumps.
   - Each page tracks `page_number`, `char_count`, `image_count`, and OCR status.
2. **Section Segmentation (`candidate_parser.py`)**:
   - Lines are matched against normalized section headers (`Summary`, `Skills`, `Experience`, `Projects`, `Education`, `Certifications`) so every line retains `(page, section, text)` provenance.
3. **Controlled Taxonomy Normalization (`taxonomy.py` + `skill_extractor.py`)**:
   - Uses boundary-safe regex patterns (`(?<![A-Za-z0-9_])...(?![A-Za-z0-9_])`) supporting punctuation-heavy skills like `C++`, `C#`, `Next.js`, `Node.js`, `CI/CD`, and `UI/UX`.
   - Applies spaCy lemmatization as a secondary pass for multi-word skills.
   - Aggregates up to 5 verbatim evidence snippets per skill with confidence scores weighted by section reliability (Experience/Projects > bare Skills list).

## 3. Hybrid Matching & Scoring Calibration

- **Required Skills (40%)**: 1.0 credit per matched required skill, 0.5 credit per partial adjacent/semantic match, 0.0 for missing.
- **Semantic Alignment (25%)**: Cosine similarity between resume paragraph chunks and the target job description using `sentence-transformers/all-MiniLM-L6-v2` (blending top-3 chunk similarity and overall document mean, scaled transparently; falls back to TF-IDF cosine if embeddings are disabled).
- **Keyword & Domain Overlap (15%)**: Unigram + bigram TF-IDF cosine similarity via `scikit-learn`.
- **Preferred & Soft Skills (10%)**: Coverage of preferred technical and interpersonal requirements.
- **Experience & Education Alignment (10%)**: Compares merged non-overlapping resume career year spans and parsed degrees against JD minimums.

## 4. Database Schema & Row Level Security

All migrations live in `supabase/migrations/`:
- `202612030001_initial_schema.sql`: Defines `profiles`, `skill_taxonomy`, `resumes`, `job_descriptions`, `resume_analyses`, `analysis_skill_matches`, `updated_at` triggers, `on_auth_user_created` trigger, and strict `auth.uid() = user_id` RLS policies.
- `202612030002_seed_skill_taxonomy.sql`: Seeds ESCO-aligned canonical skills.
