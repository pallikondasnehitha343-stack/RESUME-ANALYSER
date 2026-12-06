import type {
  AnalysisResult,
  AuthResponse,
  HealthStatus,
  JobDescription,
  ResumeDetail,
  ResumeSummary,
  TaxonomySkill,
  UserProfile,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") {
        detail = data.detail;
      } else if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
        detail = data.detail[0].msg;
      }
    } catch {
      // ignore json parse failure
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthStatus>("/api/health"),

  signup: (email: string, password: string, full_name: string) =>
    request<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name }),
    }),

  login: (email: string, password: string) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: (token: string) => request<UserProfile>("/api/auth/me", {}, token),

  listTaxonomy: (category?: string) =>
    request<TaxonomySkill[]>(
      category ? `/api/taxonomy?category=${encodeURIComponent(category)}` : "/api/taxonomy"
    ),

  uploadResume: (token: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<ResumeSummary>("/api/resumes/upload", { method: "POST", body: form }, token);
  },

  createSampleResume: (token: string) =>
    request<ResumeSummary>("/api/resumes/sample", { method: "POST" }, token),

  listResumes: (token: string) => request<ResumeSummary[]>("/api/resumes", {}, token),

  getResume: (token: string, id: string) =>
    request<ResumeDetail>(`/api/resumes/${id}`, {}, token),

  deleteResume: (token: string, id: string) =>
    request<void>(`/api/resumes/${id}`, { method: "DELETE" }, token),

  createJob: (
    token: string,
    payload: {
      title: string;
      company?: string;
      location?: string;
      employment_type?: string;
      raw_text: string;
    }
  ) =>
    request<JobDescription>(
      "/api/jobs",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),

  listJobs: (token: string) => request<JobDescription[]>("/api/jobs", {}, token),

  deleteJob: (token: string, id: string) =>
    request<void>(`/api/jobs/${id}`, { method: "DELETE" }, token),

  runAnalysis: (token: string, resume_id: string, job_description_id: string) =>
    request<AnalysisResult>(
      "/api/analyses",
      { method: "POST", body: JSON.stringify({ resume_id, job_description_id }) },
      token
    ),

  listAnalyses: (token: string) => request<AnalysisResult[]>("/api/analyses", {}, token),

  getAnalysis: (token: string, id: string) =>
    request<AnalysisResult>(`/api/analyses/${id}`, {}, token),

  deleteAnalysis: (token: string, id: string) =>
    request<void>(`/api/analyses/${id}`, { method: "DELETE" }, token),

  downloadReport: async (
    token: string,
    analysisId: string,
    format: "pdf" | "markdown" | "json"
  ) => {
    const res = await fetch(
      `${API_BASE}/api/analyses/${analysisId}/report?format=${format}`,
      {
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    if (!res.ok) {
      throw new ApiError("Failed to download analysis report.", res.status);
    }
    const blob = await res.blob();
    const ext = format === "markdown" ? "md" : format;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `resume-analysis-${analysisId.slice(0, 8)}.${ext}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
