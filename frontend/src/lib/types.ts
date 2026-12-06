export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  auth_mode: "supabase" | "local";
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface SkillEvidence {
  page: number;
  section: string;
  snippet: string;
  matched_term: string;
  match_method: "exact" | "alias" | "spacy_ner" | "semantic";
  confidence: number;
}

export interface ExtractedSkill {
  canonical_name: string;
  slug: string;
  category: "technical" | "soft" | "tool" | "domain" | "language" | "certification";
  subcategory: string;
  esco_uri?: string | null;
  confidence: number;
  evidence: SkillEvidence[];
}

export interface CandidateEducation {
  institution?: string | null;
  degree?: string | null;
  field_of_study?: string | null;
  year_span?: string | null;
  raw_line: string;
}

export interface CandidateExperience {
  role?: string | null;
  organization?: string | null;
  duration?: string | null;
  highlights: string[];
}

export interface CandidateProfile {
  full_name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  links: string[];
  summary?: string | null;
  estimated_years_experience?: number | null;
  sections_detected: string[];
  education: CandidateEducation[];
  experience: CandidateExperience[];
  projects: string[];
  certifications: string[];
}

export interface ResumeSummary {
  id: string;
  filename: string;
  file_size_bytes: number;
  page_count: number;
  extraction_method: string;
  ocr_used: boolean;
  extraction_warnings: string[];
  parsed_candidate: CandidateProfile;
  extracted_skills: ExtractedSkill[];
  created_at: string;
}

export interface ResumeDetail extends ResumeSummary {
  raw_text: string;
}

export interface JobSkillRequirement {
  canonical_name: string;
  slug: string;
  category: string;
  esco_uri?: string | null;
  requirement_level: "required" | "preferred" | "soft";
  matched_term: string;
  evidence_snippet: string;
}

export interface JobDescription {
  id: string;
  title: string;
  company?: string | null;
  location?: string | null;
  employment_type?: string | null;
  raw_text: string;
  required_skills: JobSkillRequirement[];
  preferred_skills: JobSkillRequirement[];
  soft_skills: JobSkillRequirement[];
  min_experience_years?: number | null;
  education_requirements: string[];
  created_at: string;
}

export interface SkillMatchDetail {
  skill_name: string;
  slug: string;
  category: string;
  esco_uri?: string | null;
  requirement_level: "required" | "preferred" | "soft";
  match_status: "matched" | "partial" | "missing";
  similarity_score: number;
  match_method: "exact" | "alias" | "spacy_ner" | "semantic" | "none";
  explanation: string;
  evidence_text?: string | null;
  evidence_section?: string | null;
  evidence_page?: number | null;
  related_resume_skill?: string | null;
}

export interface ImprovementSuggestion {
  priority: "high" | "medium" | "low";
  category: string;
  title: string;
  rationale: string;
  action_step: string;
  related_skills: string[];
}

export interface ScoreComponent {
  name: string;
  weight: number;
  raw_score: number;
  weighted_contribution: number;
  explanation: string;
}

export interface ScoreBreakdown {
  formula_description: string;
  components: ScoreComponent[];
  disclaimer: string;
}

export interface AnalysisResult {
  id: string;
  resume_id: string;
  job_description_id: string;
  resume_filename?: string | null;
  job_title?: string | null;
  job_company?: string | null;
  overall_score: number;
  required_skill_score: number;
  preferred_skill_score: number;
  semantic_similarity_score: number;
  keyword_tfidf_score: number;
  experience_alignment_score: number;
  score_breakdown: ScoreBreakdown;
  matched_skills: SkillMatchDetail[];
  partial_skills: SkillMatchDetail[];
  missing_skills: SkillMatchDetail[];
  resume_extra_skills: ExtractedSkill[];
  evidence_highlights: Array<{
    skill: string;
    requirement_level: string;
    section: string;
    page: number;
    snippet: string;
    confidence: number;
  }>;
  improvement_suggestions: ImprovementSuggestion[];
  summary_narrative: string;
  model_metadata: Record<string, unknown>;
  created_at: string;
}

export interface TaxonomySkill {
  id: string;
  canonical_name: string;
  slug: string;
  esco_uri?: string | null;
  category: string;
  subcategory: string;
  aliases: string[];
  description?: string | null;
}

export interface HealthStatus {
  status: string;
  database_mode: "supabase_postgres" | "sqlite_dev_fallback";
  auth_mode: "supabase" | "local_dev_fallback";
  spacy_model_loaded: boolean;
  semantic_embeddings_enabled: boolean;
  taxonomy_skill_count: number;
}
