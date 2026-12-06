-- AI-Powered Resume Analyzer with Explainable Skill Extraction and Intelligent Job Matching
-- Initial Supabase PostgreSQL schema with constraints, indexes, triggers, and Row Level Security.

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- Utility trigger function for updated_at timestamps
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- 1. User profiles (extends Supabase auth.users)
-- ---------------------------------------------------------------------------
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null unique,
  full_name text,
  target_role text,
  experience_level text check (experience_level in ('student', 'fresher', 'junior', 'mid', 'senior')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger trg_profiles_updated_at
before update on public.profiles
for each row execute function public.set_updated_at();

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, email, full_name)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'full_name', '')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- 2. Controlled Skill Taxonomy (ESCO-aligned occupational skill catalog)
-- ---------------------------------------------------------------------------
create table if not exists public.skill_taxonomy (
  id uuid primary key default gen_random_uuid(),
  canonical_name text not null unique,
  slug text not null unique,
  esco_uri text,
  category text not null check (category in ('technical', 'soft', 'tool', 'domain', 'language', 'certification')),
  subcategory text not null default 'general',
  aliases jsonb not null default '[]'::jsonb,
  description text,
  created_at timestamptz not null default now()
);

create index if not exists idx_skill_taxonomy_category on public.skill_taxonomy(category);
create index if not exists idx_skill_taxonomy_slug on public.skill_taxonomy(slug);

-- ---------------------------------------------------------------------------
-- 3. Uploaded & Parsed Resumes
-- ---------------------------------------------------------------------------
create table if not exists public.resumes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  filename text not null check (char_length(filename) between 1 and 255),
  file_size_bytes integer not null check (file_size_bytes > 0 and file_size_bytes <= 10485760),
  file_sha256 text not null check (char_length(file_sha256) = 64),
  page_count integer not null default 1 check (page_count >= 1 and page_count <= 50),
  extraction_method text not null check (extraction_method in ('pymupdf', 'pypdf', 'ocr_tesseract', 'hybrid')),
  ocr_used boolean not null default false,
  extraction_warnings jsonb not null default '[]'::jsonb,
  raw_text text not null,
  parsed_candidate jsonb not null default '{}'::jsonb,
  extracted_skills jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_resumes_user_created on public.resumes(user_id, created_at desc);
create index if not exists idx_resumes_user_sha256 on public.resumes(user_id, file_sha256);

create trigger trg_resumes_updated_at
before update on public.resumes
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 4. Job Descriptions
-- ---------------------------------------------------------------------------
create table if not exists public.job_descriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 2 and 200),
  company text,
  location text,
  employment_type text,
  raw_text text not null check (char_length(raw_text) >= 20),
  required_skills jsonb not null default '[]'::jsonb,
  preferred_skills jsonb not null default '[]'::jsonb,
  soft_skills jsonb not null default '[]'::jsonb,
  min_experience_years numeric(4,1) check (min_experience_years is null or (min_experience_years >= 0 and min_experience_years <= 50)),
  education_requirements jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_job_descriptions_user_created on public.job_descriptions(user_id, created_at desc);

create trigger trg_job_descriptions_updated_at
before update on public.job_descriptions
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- 5. Resume vs. Job Description Analyses
-- ---------------------------------------------------------------------------
create table if not exists public.resume_analyses (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  resume_id uuid not null references public.resumes(id) on delete cascade,
  job_description_id uuid not null references public.job_descriptions(id) on delete cascade,
  overall_score numeric(5,2) not null check (overall_score >= 0 and overall_score <= 100),
  required_skill_score numeric(5,2) not null check (required_skill_score >= 0 and required_skill_score <= 100),
  preferred_skill_score numeric(5,2) not null check (preferred_skill_score >= 0 and preferred_skill_score <= 100),
  semantic_similarity_score numeric(5,2) not null check (semantic_similarity_score >= 0 and semantic_similarity_score <= 100),
  keyword_tfidf_score numeric(5,2) not null check (keyword_tfidf_score >= 0 and keyword_tfidf_score <= 100),
  experience_alignment_score numeric(5,2) not null check (experience_alignment_score >= 0 and experience_alignment_score <= 100),
  score_breakdown jsonb not null default '{}'::jsonb,
  matched_skills jsonb not null default '[]'::jsonb,
  partial_skills jsonb not null default '[]'::jsonb,
  missing_skills jsonb not null default '[]'::jsonb,
  resume_extra_skills jsonb not null default '[]'::jsonb,
  evidence_highlights jsonb not null default '[]'::jsonb,
  improvement_suggestions jsonb not null default '[]'::jsonb,
  summary_narrative text not null,
  model_metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists idx_resume_analyses_user_created on public.resume_analyses(user_id, created_at desc);
create index if not exists idx_resume_analyses_resume_id on public.resume_analyses(resume_id);
create index if not exists idx_resume_analyses_job_id on public.resume_analyses(job_description_id);

-- ---------------------------------------------------------------------------
-- 6. Normalized Skill-Level Match Rows (Explainability & Audit Trail)
-- ---------------------------------------------------------------------------
create table if not exists public.analysis_skill_matches (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null references public.resume_analyses(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  skill_name text not null,
  taxonomy_id uuid references public.skill_taxonomy(id) on delete set null,
  requirement_level text not null check (requirement_level in ('required', 'preferred', 'soft')),
  match_status text not null check (match_status in ('matched', 'partial', 'missing')),
  similarity_score numeric(5,4) not null check (similarity_score >= 0 and similarity_score <= 1),
  match_method text not null check (match_method in ('exact', 'alias', 'spacy_ner', 'semantic', 'none')),
  evidence_text text,
  evidence_section text,
  evidence_page integer check (evidence_page is null or evidence_page >= 1),
  created_at timestamptz not null default now()
);

create index if not exists idx_analysis_skill_matches_analysis on public.analysis_skill_matches(analysis_id);
create index if not exists idx_analysis_skill_matches_user on public.analysis_skill_matches(user_id);

-- ---------------------------------------------------------------------------
-- Row Level Security (RLS)
-- ---------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.skill_taxonomy enable row level security;
alter table public.resumes enable row level security;
alter table public.job_descriptions enable row level security;
alter table public.resume_analyses enable row level security;
alter table public.analysis_skill_matches enable row level security;

-- Profiles: users can view and update only their own profile
create policy "profiles_select_own"
  on public.profiles for select
  to authenticated
  using (auth.uid() = id);

create policy "profiles_insert_own"
  on public.profiles for insert
  to authenticated
  with check (auth.uid() = id);

create policy "profiles_update_own"
  on public.profiles for update
  to authenticated
  using (auth.uid() = id)
  with check (auth.uid() = id);

-- Skill taxonomy: readable by authenticated users, managed by service role
create policy "skill_taxonomy_read_authenticated"
  on public.skill_taxonomy for select
  to authenticated
  using (true);

-- Resumes: strictly user-owned
create policy "resumes_select_own"
  on public.resumes for select
  to authenticated
  using (auth.uid() = user_id);

create policy "resumes_insert_own"
  on public.resumes for insert
  to authenticated
  with check (auth.uid() = user_id);

create policy "resumes_update_own"
  on public.resumes for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "resumes_delete_own"
  on public.resumes for delete
  to authenticated
  using (auth.uid() = user_id);

-- Job descriptions: strictly user-owned
create policy "job_descriptions_select_own"
  on public.job_descriptions for select
  to authenticated
  using (auth.uid() = user_id);

create policy "job_descriptions_insert_own"
  on public.job_descriptions for insert
  to authenticated
  with check (auth.uid() = user_id);

create policy "job_descriptions_update_own"
  on public.job_descriptions for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "job_descriptions_delete_own"
  on public.job_descriptions for delete
  to authenticated
  using (auth.uid() = user_id);

-- Resume analyses: strictly user-owned
create policy "resume_analyses_select_own"
  on public.resume_analyses for select
  to authenticated
  using (auth.uid() = user_id);

create policy "resume_analyses_insert_own"
  on public.resume_analyses for insert
  to authenticated
  with check (auth.uid() = user_id);

create policy "resume_analyses_delete_own"
  on public.resume_analyses for delete
  to authenticated
  using (auth.uid() = user_id);

-- Analysis skill matches: strictly user-owned
create policy "analysis_skill_matches_select_own"
  on public.analysis_skill_matches for select
  to authenticated
  using (auth.uid() = user_id);

create policy "analysis_skill_matches_insert_own"
  on public.analysis_skill_matches for insert
  to authenticated
  with check (auth.uid() = user_id);

create policy "analysis_skill_matches_delete_own"
  on public.analysis_skill_matches for delete
  to authenticated
  using (auth.uid() = user_id);
