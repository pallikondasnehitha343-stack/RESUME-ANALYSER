"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  CheckCircle2,
  ChevronRight,
  FileText,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { ApiError, api } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import type {
  AnalysisResult,
  JobDescription,
  ResumeDetail,
  ResumeSummary,
} from "@/lib/types";

const SAMPLE_JD = {
  title: "Junior AI / Full-Stack Software Engineer",
  company: "NovaMind Labs",
  location: "Bengaluru / Hybrid",
  raw_text: `Requirements:
- Strong proficiency in Python, FastAPI, TypeScript, React, and Next.js.
- Hands-on experience designing PostgreSQL schemas, REST APIs, and automated testing (pytest).
- Familiarity with Natural Language Processing (NLP), spaCy, scikit-learn, and Docker containers.
- 1+ years of software engineering or internship experience.
- Bachelor's degree in Computer Science, Information Technology, or related field.

Preferred:
- Experience with Kubernetes, Amazon Web Services (AWS), and CI/CD pipelines is a plus.
- Strong Communication, Problem Solving, and Teamwork & Collaboration skills.`,
};

export default function DashboardPage() {
  const { user, token, loading: authLoading } = useAuth();
  const router = useRouter();

  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [analyses, setAnalyses] = useState<AnalysisResult[]>([]);

  const [selectedResumeId, setSelectedResumeId] = useState<string>("");
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [resumeTab, setResumeTab] = useState<"profile" | "skills" | "raw">("profile");
  const [resumeDetail, setResumeDetail] = useState<ResumeDetail | null>(null);
  const [loadingRawText, setLoadingRawText] = useState(false);
  const [selectedFileName, setSelectedFileName] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [loadingData, setLoadingData] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [savingJob, setSavingJob] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);

  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const [jobTitle, setJobTitle] = useState("");
  const [jobCompany, setJobCompany] = useState("");
  const [jobLocation, setJobLocation] = useState("");
  const [jobText, setJobText] = useState("");

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/auth");
    }
  }, [authLoading, user, router]);

  const loadWorkspaceData = useCallback(async () => {
    if (!token) return;
    setLoadingData(true);
    try {
      const [resList, jobList, analysisList] = await Promise.all([
        api.listResumes(token),
        api.listJobs(token),
        api.listAnalyses(token),
      ]);
      setResumes(resList);
      setJobs(jobList);
      setAnalyses(analysisList);
      setSelectedResumeId((prev) => prev || resList[0]?.id || "");
      setSelectedJobId((prev) => prev || jobList[0]?.id || "");
    } catch (err) {
      setErrorMessage(
        err instanceof ApiError ? err.message : "Failed to load workspace data."
      );
    } finally {
      setLoadingData(false);
    }
  }, [token]);

  useEffect(() => {
    if (token) {
      void loadWorkspaceData();
    }
  }, [token, loadWorkspaceData]);

  useEffect(() => {
    if (!token || !selectedResumeId || resumeTab !== "raw") {
      return;
    }
    if (resumeDetail?.id === selectedResumeId) {
      return;
    }
    let active = true;
    setLoadingRawText(true);
    api
      .getResume(token, selectedResumeId)
      .then((detail) => {
        if (active) setResumeDetail(detail);
      })
      .catch(() => null)
      .finally(() => {
        if (active) setLoadingRawText(false);
      });
    return () => {
      active = false;
    };
  }, [token, selectedResumeId, resumeTab, resumeDetail?.id]);

  const uploadPdfFile = async (file: File) => {
    if (!token) {
      setErrorMessage("Your session is not active. Please sign in again before uploading.");
      return;
    }
    setErrorMessage(null);
    setStatusMessage(null);

    const isPdf =
      file.name.toLowerCase().endsWith(".pdf") || file.type === "application/pdf";
    if (!isPdf) {
      setErrorMessage("Please upload a valid PDF (.pdf) resume file.");
      return;
    }

    setSelectedFileName(file.name);
    setUploading(true);
    try {
      const created = await api.uploadResume(token, file);
      setResumes((prev) => [created, ...prev]);
      setSelectedResumeId(created.id);
      setStatusMessage(
        `Parsed "${created.filename}" (${created.extracted_skills.length} skills extracted across ${created.page_count} page(s)).`
      );
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Resume upload failed.");
    } finally {
      setUploading(false);
      setSelectedFileName(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleFileInput = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      await uploadPdfFile(file);
    }
  };

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      await uploadPdfFile(file);
    }
  };

  const handleLoadSampleResume = async () => {
    if (!token) return;
    setErrorMessage(null);
    setStatusMessage(null);
    setUploading(true);
    try {
      const created = await api.createSampleResume(token);
      setResumes((prev) => [created, ...prev]);
      setSelectedResumeId(created.id);
      setStatusMessage(
        `Generated & parsed sample PDF "${created.filename}" (${created.extracted_skills.length} skills extracted).`
      );
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Could not load sample resume.");
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteResume = async (id: string) => {
    if (!token) return;
    try {
      await api.deleteResume(token, id);
      setResumes((prev) => {
        const next = prev.filter((r) => r.id !== id);
        if (selectedResumeId === id) {
          setSelectedResumeId(next[0]?.id ?? "");
        }
        return next;
      });
      setAnalyses((prev) => prev.filter((a) => a.resume_id !== id));
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Could not delete resume.");
    }
  };

  const handleCreateJob = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!token) return;
    setErrorMessage(null);
    setStatusMessage(null);

    if (jobTitle.trim().length < 2 || jobText.trim().length < 30) {
      setErrorMessage(
        "Please enter a job title (2+ chars) and a job description (at least 30 characters)."
      );
      return;
    }

    setSavingJob(true);
    try {
      const created = await api.createJob(token, {
        title: jobTitle.trim(),
        company: jobCompany.trim() || undefined,
        location: jobLocation.trim() || undefined,
        raw_text: jobText.trim(),
      });
      setJobs((prev) => [created, ...prev]);
      setSelectedJobId(created.id);
      setJobTitle("");
      setJobCompany("");
      setJobLocation("");
      setJobText("");
      setStatusMessage(
        `Analyzed job "${created.title}" (${created.required_skills.length} required, ${created.preferred_skills.length} preferred skills).`
      );
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Failed to save job description.");
    } finally {
      setSavingJob(false);
    }
  };

  const handleDeleteJob = async (id: string) => {
    if (!token) return;
    try {
      await api.deleteJob(token, id);
      setJobs((prev) => {
        const next = prev.filter((j) => j.id !== id);
        if (selectedJobId === id) {
          setSelectedJobId(next[0]?.id ?? "");
        }
        return next;
      });
      setAnalyses((prev) => prev.filter((a) => a.job_description_id !== id));
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Could not delete job description.");
    }
  };

  const handleDeleteAnalysis = async (id: string) => {
    if (!token) return;
    try {
      await api.deleteAnalysis(token, id);
      setAnalyses((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Could not delete analysis.");
    }
  };

  const handleRunAnalysis = async () => {
    if (!token || !selectedResumeId || !selectedJobId) return;
    setErrorMessage(null);
    setStatusMessage(null);
    setAnalyzing(true);
    try {
      const created = await api.runAnalysis(token, selectedResumeId, selectedJobId);
      setAnalyses((prev) => [created, ...prev]);
      router.push(`/analyses/${created.id}`);
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Match analysis failed.");
      setAnalyzing(false);
    }
  };

  if (authLoading || !user) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-12 text-sm text-slate-600">
        Verifying session...
      </div>
    );
  }

  const selectedResume = resumes.find((r) => r.id === selectedResumeId) ?? null;
  const selectedJob = jobs.find((j) => j.id === selectedJobId) ?? null;

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      {/* Header & Guided 3-Step Strip */}
      <div className="overflow-hidden rounded-3xl border border-indigo-200/80 bg-gradient-to-r from-white via-blue-50/75 to-purple-50/75 shadow-sm shadow-indigo-950/5">
        <div className="h-1.5 w-full bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600" />
        <div className="flex flex-col justify-between gap-4 p-6 lg:flex-row lg:items-center">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
              Resume Analysis Workspace
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Pair a PDF resume with a target job description to generate an explainable match report.
            </p>
          </div>

          <ol className="flex flex-wrap items-center gap-2 text-xs font-semibold">
            <li
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 ${
                selectedResume
                  ? "border border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "bg-slate-100 text-slate-700"
              }`}
            >
              <span>1. Resume PDF</span>
              {selectedResume && <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />}
            </li>
            <li aria-hidden="true" className="text-slate-400">
              →
            </li>
            <li
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 ${
                selectedJob
                  ? "border border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "bg-slate-100 text-slate-700"
              }`}
            >
              <span>2. Job Description</span>
              {selectedJob && <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />}
            </li>
            <li aria-hidden="true" className="text-slate-400">
              →
            </li>
            <li className="inline-flex items-center rounded-full border border-indigo-200 bg-gradient-to-r from-blue-100/80 to-purple-100/80 px-3 py-1.5 text-indigo-900">
              3. Match &amp; Export
            </li>
          </ol>
        </div>
      </div>

      <div aria-live="polite" className="space-y-3">
        {errorMessage && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
            <span>{errorMessage}</span>
          </div>
        )}
        {statusMessage && (
          <div
            role="status"
            className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900"
          >
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
            <span>{statusMessage}</span>
          </div>
        )}
      </div>

      {/* Primary Two-Column Input Workspace */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Column 1: Resume Upload & Extracted Skills */}
        <section
          aria-labelledby="resume-section-heading"
          className="flex flex-col gap-5 rounded-3xl border border-blue-200 bg-gradient-to-b from-white via-blue-50/35 to-sky-50/45 p-6 shadow-sm shadow-indigo-950/5"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2
              id="resume-section-heading"
              className="flex items-center gap-2 text-lg font-bold text-slate-900"
            >
              <FileText className="h-5 w-5 text-blue-700" aria-hidden="true" />
              <span>1. Resume (PDF)</span>
            </h2>
            <button
              type="button"
              disabled={uploading}
              onClick={handleLoadSampleResume}
              className="inline-flex min-h-9 items-center rounded-lg border border-slate-300 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-60"
            >
              Try Sample Resume PDF
            </button>
          </div>

          <div
            onDragEnter={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={(e) => {
              e.preventDefault();
              setIsDragging(false);
            }}
            onDrop={handleDrop}
            className={`rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
              isDragging
                ? "border-indigo-600 bg-indigo-100/70"
                : "border-blue-300 bg-gradient-to-br from-blue-50/90 to-indigo-50/70 hover:border-indigo-400"
            }`}
          >
            <UploadCloud className="mx-auto h-8 w-8 text-blue-700" aria-hidden="true" />
            <p className="mt-2 text-sm font-semibold text-slate-800">
              {uploading
                ? `Processing "${selectedFileName ?? "resume.pdf"}"...`
                : "Drag and drop your PDF resume here"}
            </p>
            <p className="mt-0.5 text-xs text-slate-500">PDF only • Max 10 MB</p>

            <div className="btn-gradient relative mt-4 inline-flex min-h-10 items-center justify-center overflow-hidden rounded-xl px-4 py-2 text-xs font-semibold">
              <span aria-hidden="true">
                {uploading ? "Uploading & Extracting..." : "Browse PDF File"}
              </span>
              <input
                ref={fileInputRef}
                id="resume-file-input"
                name="resume_file"
                type="file"
                aria-label="Browse PDF File"
                accept=".pdf,application/pdf"
                disabled={uploading}
                onChange={handleFileInput}
                className="absolute inset-0 h-full w-full cursor-pointer opacity-0 disabled:cursor-not-allowed"
              />
            </div>
          </div>

          {loadingData ? (
            <p className="text-sm text-slate-500">Loading saved resumes...</p>
          ) : resumes.length === 0 ? (
            <p className="rounded-lg bg-slate-50 p-4 text-sm text-slate-600">
              No resumes uploaded yet. Browse a PDF or click &ldquo;Try Sample Resume PDF&rdquo;
              above.
            </p>
          ) : (
            <fieldset className="space-y-2">
              <legend className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Select resume for analysis ({resumes.length})
              </legend>
              <div className="space-y-2">
                {resumes.map((resume) => {
                  const selected = resume.id === selectedResumeId;
                  return (
                    <div
                      key={resume.id}
                      className={`flex items-center justify-between gap-3 rounded-xl border p-3 ${
                        selected
                          ? "border-blue-600 bg-blue-50/60"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      }`}
                    >
                      <label className="flex min-w-0 flex-1 cursor-pointer items-center gap-3">
                        <input
                          type="radio"
                          name="selected_resume"
                          value={resume.id}
                          checked={selected}
                          onChange={() => setSelectedResumeId(resume.id)}
                          className="h-4 w-4 accent-blue-700"
                        />
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-slate-900">
                            {resume.filename}
                          </p>
                          <p className="text-xs text-slate-600">
                            {resume.extracted_skills.length} skills • {resume.page_count} page(s) •{" "}
                            {resume.extraction_method}
                          </p>
                        </div>
                      </label>
                      <button
                        type="button"
                        onClick={() => handleDeleteResume(resume.id)}
                        aria-label={`Delete resume ${resume.filename}`}
                        className="inline-flex min-h-9 min-w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-rose-50 hover:text-rose-700"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </fieldset>
          )}

          {selectedResume && (
            <div className="space-y-4 rounded-2xl border border-blue-200 bg-gradient-to-br from-blue-50/90 via-indigo-50/50 to-white p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-slate-900">
                  Extracted Resume Intelligence
                </h3>
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="rounded-full border border-blue-200 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-blue-800">
                    {selectedResume.page_count} page(s) • {selectedResume.extraction_method}
                  </span>
                  {selectedResume.parsed_candidate.estimated_years_experience != null && (
                    <span className="rounded-full border border-indigo-200 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-indigo-800">
                      ~{selectedResume.parsed_candidate.estimated_years_experience} yrs exp
                    </span>
                  )}
                </div>
              </div>

              {selectedResume.extraction_warnings.length > 0 && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                  {selectedResume.extraction_warnings.join(" ")}
                </div>
              )}

              <div
                role="tablist"
                aria-label="Inspect extracted resume details"
                className="flex gap-1 rounded-xl border border-indigo-100 bg-white/80 p-1"
              >
                {[
                  { id: "profile" as const, label: "Candidate & Qualifications" },
                  {
                    id: "skills" as const,
                    label: `Skills & Evidence (${selectedResume.extracted_skills.length})`,
                  },
                  { id: "raw" as const, label: "Processed Text" },
                ].map((tab) => {
                  const active = resumeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => setResumeTab(tab.id)}
                      className={`min-h-9 flex-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                        active
                          ? "bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-2xs"
                          : "text-slate-600 hover:bg-blue-50 hover:text-slate-900"
                      }`}
                    >
                      {tab.label}
                    </button>
                  );
                })}
              </div>

              {resumeTab === "profile" && (
                <div className="max-h-96 space-y-3 overflow-y-auto pr-1 text-xs">
                  {/* Candidate Contact & Summary */}
                  <div className="rounded-xl border border-indigo-100 bg-white p-3 space-y-1.5">
                    <p className="font-bold text-slate-900">Candidate Information</p>
                    <p className="text-slate-700">
                      <span className="font-semibold">Name:</span>{" "}
                      {selectedResume.parsed_candidate.full_name || "Not detected"}
                      {selectedResume.parsed_candidate.email
                        ? ` • ${selectedResume.parsed_candidate.email}`
                        : ""}
                      {selectedResume.parsed_candidate.phone
                        ? ` • ${selectedResume.parsed_candidate.phone}`
                        : ""}
                    </p>
                    {selectedResume.parsed_candidate.location && (
                      <p className="text-slate-700">
                        <span className="font-semibold">Location:</span>{" "}
                        {selectedResume.parsed_candidate.location}
                      </p>
                    )}
                    {selectedResume.parsed_candidate.links.length > 0 && (
                      <p className="flex flex-wrap gap-2 text-slate-700">
                        <span className="font-semibold">Links:</span>
                        {selectedResume.parsed_candidate.links.map((url) => (
                          <a
                            key={url}
                            href={url}
                            target="_blank"
                            rel="noreferrer"
                            className="font-medium text-blue-700 underline hover:text-purple-700"
                          >
                            {url.replace(/^https?:\/\//, "")}
                          </a>
                        ))}
                      </p>
                    )}
                    {selectedResume.parsed_candidate.summary && (
                      <p className="rounded-lg bg-slate-50 p-2 text-slate-700">
                        {selectedResume.parsed_candidate.summary}
                      </p>
                    )}
                  </div>

                  {/* Qualifications & Education */}
                  <div className="rounded-xl border border-blue-100 bg-white p-3 space-y-2">
                    <p className="font-bold text-slate-900">
                      Qualifications &amp; Education (
                      {selectedResume.parsed_candidate.education.length})
                    </p>
                    {selectedResume.parsed_candidate.education.length === 0 ? (
                      <p className="text-slate-500">No education entries detected.</p>
                    ) : (
                      <ul className="space-y-1.5">
                        {selectedResume.parsed_candidate.education.map((edu, idx) => (
                          <li
                            key={`edu-${idx}`}
                            className="rounded-lg border border-blue-100 bg-blue-50/50 p-2 text-slate-800"
                          >
                            <div className="flex flex-wrap items-center gap-1.5">
                              {edu.degree && (
                                <span className="rounded bg-blue-600 px-1.5 py-0.5 text-[10px] font-bold text-white">
                                  {edu.degree}
                                </span>
                              )}
                              {edu.year_span && (
                                <span className="rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-700 border border-slate-200">
                                  {edu.year_span}
                                </span>
                              )}
                            </div>
                            <p className="mt-1">{edu.raw_line}</p>
                          </li>
                        ))}
                      </ul>
                    )}

                    {selectedResume.parsed_candidate.certifications.length > 0 && (
                      <div className="pt-1">
                        <p className="font-semibold text-slate-800">Certifications &amp; Awards:</p>
                        <ul className="mt-1 list-disc pl-4 space-y-0.5 text-slate-700">
                          {selectedResume.parsed_candidate.certifications.map((cert, idx) => (
                            <li key={`cert-${idx}`}>{cert}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  {/* Work Experience */}
                  <div className="rounded-xl border border-purple-100 bg-white p-3 space-y-2">
                    <p className="font-bold text-slate-900">
                      Work Experience ({selectedResume.parsed_candidate.experience.length})
                    </p>
                    {selectedResume.parsed_candidate.experience.length === 0 ? (
                      <p className="text-slate-500">No dated work experience entries detected.</p>
                    ) : (
                      <div className="space-y-2">
                        {selectedResume.parsed_candidate.experience.map((exp, idx) => (
                          <div
                            key={`exp-${idx}`}
                            className="rounded-lg border border-purple-100 bg-purple-50/40 p-2.5"
                          >
                            <p className="font-semibold text-slate-900">
                              {exp.role || exp.organization || "Experience Entry"}
                            </p>
                            {exp.highlights.length > 0 && (
                              <ul className="mt-1 list-disc pl-4 space-y-0.5 text-slate-700">
                                {exp.highlights.map((hl, hIdx) => (
                                  <li key={`hl-${hIdx}`}>{hl}</li>
                                ))}
                              </ul>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Projects */}
                  {selectedResume.parsed_candidate.projects.length > 0 && (
                    <div className="rounded-xl border border-indigo-100 bg-white p-3 space-y-1.5">
                      <p className="font-bold text-slate-900">
                        Projects ({selectedResume.parsed_candidate.projects.length})
                      </p>
                      <ul className="list-disc pl-4 space-y-1 text-slate-700">
                        {selectedResume.parsed_candidate.projects.map((proj, idx) => (
                          <li key={`proj-${idx}`}>{proj}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {resumeTab === "skills" && (
                <div className="max-h-96 space-y-2 overflow-y-auto pr-1">
                  {selectedResume.extracted_skills.map((skill) => (
                    <div
                      key={skill.slug}
                      className="rounded-xl border border-indigo-100 bg-white p-2.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-900">{skill.canonical_name}</span>
                        <span className="rounded bg-blue-50 px-2 py-0.5 font-mono text-[11px] text-blue-800">
                          {skill.category} • {Math.round(skill.confidence * 100)}%
                        </span>
                      </div>
                      <div className="mt-1 space-y-1">
                        {skill.evidence.map((ev, idx) => (
                          <p key={`${skill.slug}-ev-${idx}`} className="text-slate-600">
                            <span className="font-medium text-slate-800">
                              [{ev.section}, p.{ev.page}, {ev.match_method}]
                            </span>{" "}
                            &ldquo;{ev.snippet}&rdquo;
                          </p>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {resumeTab === "raw" && (
                <div className="space-y-2 text-xs">
                  <div className="flex flex-wrap gap-2 text-slate-700">
                    <span className="rounded bg-white px-2 py-1 border border-slate-200">
                      Size: {(selectedResume.file_size_bytes / 1024).toFixed(1)} KB
                    </span>
                    <span className="rounded bg-white px-2 py-1 border border-slate-200">
                      OCR Used: {selectedResume.ocr_used ? "Yes" : "No"}
                    </span>
                    <span className="rounded bg-white px-2 py-1 border border-slate-200">
                      Sections:{" "}
                      {selectedResume.parsed_candidate.sections_detected.join(", ") || "General"}
                    </span>
                  </div>
                  <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-xl border border-indigo-100 bg-white p-3 font-mono text-[11px] leading-relaxed text-slate-800">
                    {loadingRawText
                      ? "Loading extracted text..."
                      : resumeDetail?.id === selectedResume.id
                        ? resumeDetail.raw_text
                        : "Select to load extracted PDF text."}
                  </pre>
                </div>
              )}
            </div>
          )}
        </section>

        {/* Column 2: Job Description Input & Saved Jobs */}
        <section
          aria-labelledby="job-section-heading"
          className="flex flex-col gap-5 rounded-3xl border border-purple-200 bg-gradient-to-b from-white via-indigo-50/35 to-purple-50/45 p-6 shadow-sm shadow-indigo-950/5"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2
              id="job-section-heading"
              className="flex items-center gap-2 text-lg font-bold text-slate-900"
            >
              <Briefcase className="h-5 w-5 text-blue-700" aria-hidden="true" />
              <span>2. Job Description</span>
            </h2>
            <button
              type="button"
              onClick={() => {
                setJobTitle(SAMPLE_JD.title);
                setJobCompany(SAMPLE_JD.company);
                setJobLocation(SAMPLE_JD.location);
                setJobText(SAMPLE_JD.raw_text);
              }}
              className="inline-flex min-h-9 items-center rounded-lg border border-slate-300 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Load Sample JD
            </button>
          </div>

          <form onSubmit={handleCreateJob} method="POST" className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex flex-col gap-1">
                <label htmlFor="job-title" className="text-xs font-semibold text-slate-800">
                  Job title <span className="text-rose-700" aria-hidden="true">*</span>
                </label>
                <input
                  id="job-title"
                  name="title"
                  type="text"
                  required
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                  placeholder="e.g., Backend Python Engineer"
                  className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm text-slate-900"
                />
              </div>
              <div className="flex flex-col gap-1">
                <label htmlFor="job-company" className="text-xs font-semibold text-slate-800">
                  Company (optional)
                </label>
                <input
                  id="job-company"
                  name="company"
                  type="text"
                  value={jobCompany}
                  onChange={(e) => setJobCompany(e.target.value)}
                  placeholder="e.g., Acme Corp"
                  className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm text-slate-900"
                />
              </div>
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="job-location" className="text-xs font-semibold text-slate-800">
                Location (optional)
              </label>
              <input
                id="job-location"
                name="location"
                type="text"
                value={jobLocation}
                onChange={(e) => setJobLocation(e.target.value)}
                placeholder="e.g., Remote / Bengaluru"
                className="min-h-11 rounded-xl border border-slate-300 px-3 text-sm text-slate-900"
              />
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="job-raw-text" className="text-xs font-semibold text-slate-800">
                Full job description <span className="text-rose-700" aria-hidden="true">*</span>
              </label>
              <textarea
                id="job-raw-text"
                name="raw_text"
                required
                rows={6}
                value={jobText}
                onChange={(e) => setJobText(e.target.value)}
                placeholder="Paste required qualifications, preferred skills, and responsibilities..."
                className="rounded-xl border border-slate-300 p-3 text-sm text-slate-900"
              />
            </div>

            <button
              type="submit"
              disabled={savingJob}
              className="inline-flex min-h-11 w-full items-center justify-center rounded-xl border border-blue-700 bg-white px-4 py-2 text-sm font-semibold text-blue-800 hover:bg-blue-50 disabled:opacity-60"
            >
              {savingJob ? "Extracting Job Requirements..." : "Save & Parse Job Description"}
            </button>
          </form>

          {jobs.length > 0 && (
            <fieldset className="space-y-2">
              <legend className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Select target job description ({jobs.length})
              </legend>
              <div className="space-y-2">
                {jobs.map((job) => {
                  const selected = job.id === selectedJobId;
                  return (
                    <div
                      key={job.id}
                      className={`flex items-center justify-between gap-3 rounded-xl border p-3 ${
                        selected
                          ? "border-blue-600 bg-blue-50/60"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      }`}
                    >
                      <label className="flex min-w-0 flex-1 cursor-pointer items-center gap-3">
                        <input
                          type="radio"
                          name="selected_job"
                          value={job.id}
                          checked={selected}
                          onChange={() => setSelectedJobId(job.id)}
                          className="h-4 w-4 accent-blue-700"
                        />
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-slate-900">
                            {job.title}
                            {job.company ? ` — ${job.company}` : ""}
                          </p>
                          <p className="text-xs text-slate-600">
                            {job.required_skills.length} required • {job.preferred_skills.length}{" "}
                            preferred • {job.soft_skills.length} soft
                          </p>
                        </div>
                      </label>
                      <button
                        type="button"
                        onClick={() => handleDeleteJob(job.id)}
                        aria-label={`Delete job ${job.title}`}
                        className="inline-flex min-h-9 min-w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-rose-50 hover:text-rose-700"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </fieldset>
          )}

          {selectedJob && (
            <div className="space-y-2.5 rounded-2xl border border-purple-200 bg-gradient-to-br from-indigo-50/70 to-purple-50/70 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold text-slate-900">Parsed Job Requirements</h3>
                {selectedJob.min_experience_years != null && (
                  <span className="rounded-full border border-purple-200 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-purple-900">
                    Min {selectedJob.min_experience_years}+ yrs exp
                  </span>
                )}
              </div>
              {selectedJob.education_requirements.length > 0 && (
                <p className="rounded-lg border border-purple-100 bg-white/80 px-2.5 py-1.5 text-xs text-slate-700">
                  <span className="font-semibold text-slate-900">Qualifications:</span>{" "}
                  {selectedJob.education_requirements.join(" • ")}
                </p>
              )}
              <div className="flex flex-wrap gap-1.5">
                {selectedJob.required_skills.map((s) => (
                  <span
                    key={`req-${s.slug}`}
                    className="rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-900"
                  >
                    Required: {s.canonical_name}
                  </span>
                ))}
                {selectedJob.preferred_skills.map((s) => (
                  <span
                    key={`pref-${s.slug}`}
                    className="rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs font-medium text-slate-700"
                  >
                    Preferred: {s.canonical_name}
                  </span>
                ))}
                {selectedJob.soft_skills.map((s) => (
                  <span
                    key={`soft-${s.slug}`}
                    className="rounded-md border border-purple-200 bg-purple-50 px-2 py-0.5 text-xs font-medium text-purple-900"
                  >
                    Soft: {s.canonical_name}
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Natural Step 3 Action Bar right below both input cards */}
      <section
        aria-label="Run match analysis"
        className="flex flex-col justify-between gap-4 rounded-2xl border border-indigo-200/80 bg-gradient-to-r from-blue-50/90 via-indigo-50/80 to-purple-50/90 p-5 shadow-sm sm:flex-row sm:items-center"
      >
        <div className="space-y-1 text-sm">
          <p className="font-bold text-slate-900">Ready to evaluate alignment</p>
          <p className="text-xs text-slate-700">
            <span className="font-semibold">Resume:</span>{" "}
            {selectedResume ? selectedResume.filename : "Select or upload a PDF resume"}{" "}
            <span aria-hidden="true" className="mx-1.5">
              •
            </span>
            <span className="font-semibold">Target Job:</span>{" "}
            {selectedJob ? selectedJob.title : "Save or select a job description"}
          </p>
        </div>
        <button
          type="button"
          onClick={handleRunAnalysis}
          disabled={!selectedResumeId || !selectedJobId || analyzing}
          className="btn-gradient inline-flex min-h-12 shrink-0 items-center justify-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          <span>{analyzing ? "Computing Match..." : "Analyze Match & Generate Report"}</span>
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </button>
      </section>

      {/* Analysis History & Comparison */}
      <section
        aria-labelledby="history-heading"
        className="rounded-3xl border border-indigo-200/80 bg-gradient-to-b from-white to-blue-50/40 p-6 shadow-sm shadow-indigo-950/5"
      >
        <h2 id="history-heading" className="text-lg font-bold text-slate-900">
          3. Recent Match Analyses ({analyses.length})
        </h2>
        <p className="mt-1 text-xs text-slate-600">
          Compare your resume across multiple job descriptions and inspect detailed skill evidence.
        </p>

        {analyses.length === 0 ? (
          <p className="mt-4 rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
            No analyses run yet. Select a resume and job description above, then click &ldquo;Analyze
            Match &amp; Generate Report&rdquo;.
          </p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <caption className="visually-hidden">Saved resume match analyses</caption>
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                  <th scope="col" className="py-3 pr-4">
                    Resume
                  </th>
                  <th scope="col" className="py-3 pr-4">
                    Target Job
                  </th>
                  <th scope="col" className="py-3 pr-4">
                    Overall Match
                  </th>
                  <th scope="col" className="py-3 pr-4">
                    Skill Breakdown
                  </th>
                  <th scope="col" className="py-3 text-right">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {analyses.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50">
                    <td className="py-3 pr-4 font-medium text-slate-900">
                      {item.resume_filename || item.resume_id}
                    </td>
                    <td className="py-3 pr-4 text-slate-700">
                      {item.job_title || item.job_description_id}
                      {item.job_company ? ` (${item.job_company})` : ""}
                    </td>
                    <td className="py-3 pr-4 font-bold text-slate-900">
                      {item.overall_score.toFixed(1)}%
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-600">
                      <span className="font-semibold text-emerald-800">
                        {item.matched_skills.length} matched
                      </span>
                      {" • "}
                      <span className="font-semibold text-amber-800">
                        {item.partial_skills.length} partial
                      </span>
                      {" • "}
                      <span className="font-semibold text-rose-800">
                        {item.missing_skills.length} missing
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      <div className="inline-flex items-center justify-end gap-2">
                        <Link
                          href={`/analyses/${item.id}`}
                          className="inline-flex min-h-9 items-center gap-1 rounded-lg bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-800 hover:bg-blue-100"
                        >
                          <span>Inspect Report</span>
                          <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => handleDeleteAnalysis(item.id)}
                          aria-label={`Delete analysis for ${item.job_title || item.id}`}
                          className="inline-flex min-h-9 min-w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-rose-50 hover:text-rose-700"
                        >
                          <Trash2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
