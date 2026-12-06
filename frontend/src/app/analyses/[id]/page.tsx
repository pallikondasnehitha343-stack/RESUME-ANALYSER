"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  FileText,
  Lightbulb,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { ApiError, api } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import { ScoreRing } from "@/components/ScoreRing";
import type { AnalysisResult, ResumeDetail, SkillMatchDetail } from "@/lib/types";

type TabId = "all" | "matched" | "partial" | "missing" | "extra";

export default function AnalysisDetailPage() {
  const params = useParams<{ id: string }>();
  const analysisId = params.id;
  const { user, token, loading: authLoading } = useAuth();
  const router = useRouter();

  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [resume, setResume] = useState<ResumeDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabId>("all");

  const tabRefs = useRef<Record<TabId, HTMLButtonElement | null>>({
    all: null,
    matched: null,
    partial: null,
    missing: null,
    extra: null,
  });

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/auth");
    }
  }, [authLoading, user, router]);

  useEffect(() => {
    if (!token || !analysisId) return;
    setLoading(true);
    api
      .getAnalysis(token, analysisId)
      .then(async (data) => {
        setAnalysis(data);
        try {
          const resDetail = await api.getResume(token, data.resume_id);
          setResume(resDetail);
        } catch {
          // optional enrichment
        }
      })
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Failed to load analysis.");
      })
      .finally(() => setLoading(false));
  }, [token, analysisId]);

  const handleDownload = async (format: "pdf" | "markdown" | "json") => {
    if (!token || !analysis) return;
    setDownloading(format);
    try {
      await api.downloadReport(token, analysis.id, format);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to download report.");
    } finally {
      setDownloading(null);
    }
  };

  const allSkillRows: SkillMatchDetail[] = useMemo(() => {
    if (!analysis) return [];
    return [...analysis.matched_skills, ...analysis.partial_skills, ...analysis.missing_skills];
  }, [analysis]);

  const tabs: Array<{ id: TabId; label: string; count: number }> = useMemo(() => {
    if (!analysis) return [];
    return [
      { id: "all", label: "All Job Skills", count: allSkillRows.length },
      { id: "matched", label: "Matched", count: analysis.matched_skills.length },
      { id: "partial", label: "Partial Match", count: analysis.partial_skills.length },
      { id: "missing", label: "Missing", count: analysis.missing_skills.length },
      { id: "extra", label: "Additional Resume Skills", count: analysis.resume_extra_skills.length },
    ];
  }, [analysis, allSkillRows.length]);

  const handleTabKeyDown = (e: React.KeyboardEvent, idx: number) => {
    if (!tabs.length) return;
    let nextIdx: number | null = null;
    if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
    else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
    else if (e.key === "Home") nextIdx = 0;
    else if (e.key === "End") nextIdx = tabs.length - 1;

    if (nextIdx !== null) {
      e.preventDefault();
      const targetTab = tabs[nextIdx].id;
      setActiveTab(targetTab);
      tabRefs.current[targetTab]?.focus();
    }
  };

  if (authLoading || loading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-12 text-sm text-slate-600">
        Loading analysis report...
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12 space-y-4">
        <div role="alert" className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error || "Analysis report not found."}</span>
        </div>
        <Link href="/dashboard" className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-700 hover:underline">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>Back to Workspace</span>
        </Link>
      </div>
    );
  }

  const visibleSkillRows =
    activeTab === "all"
      ? allSkillRows
      : activeTab === "matched"
        ? analysis.matched_skills
        : activeTab === "partial"
          ? analysis.partial_skills
          : activeTab === "missing"
            ? analysis.missing_skills
            : [];

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-6 sm:flex-row sm:items-center">
        <div>
          <Link
            href="/dashboard"
            className="mb-2 inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Back to Workspace</span>
          </Link>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
            {analysis.job_title || "Job Match Analysis"}
            {analysis.job_company ? ` — ${analysis.job_company}` : ""}
          </h1>
          <p className="mt-1 flex items-center gap-2 text-sm text-slate-600">
            <FileText className="h-4 w-4 text-slate-400" aria-hidden="true" />
            <span>Resume: {analysis.resume_filename || analysis.resume_id}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Download analysis reports">
          {(["pdf", "markdown", "json"] as const).map((fmt) => (
            <button
              key={fmt}
              type="button"
              onClick={() => handleDownload(fmt)}
              disabled={downloading !== null}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold uppercase tracking-wide text-slate-800 shadow-sm hover:bg-slate-50 disabled:opacity-60"
            >
              <Download className="h-3.5 w-3.5 text-blue-700" aria-hidden="true" />
              <span>{downloading === fmt ? "Exporting..." : `Export ${fmt}`}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Top Overview: Score Gauge + Breakdown */}
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="flex flex-col items-center justify-center rounded-3xl border border-indigo-200 bg-gradient-to-br from-white via-blue-50/80 to-purple-50/80 p-6 shadow-sm shadow-indigo-950/5">
          <ScoreRing score={analysis.overall_score} />
          <p className="mt-4 text-center text-sm leading-relaxed text-slate-700">
            {analysis.summary_narrative}
          </p>
        </section>

        <section
          aria-labelledby="breakdown-heading"
          className="lg:col-span-2 rounded-3xl border border-blue-200 bg-gradient-to-b from-white via-blue-50/35 to-indigo-50/40 p-6 shadow-sm shadow-indigo-950/5"
        >
          <h2 id="breakdown-heading" className="text-lg font-bold text-slate-900">
            Transparent Score Breakdown
          </h2>
          <p className="mt-1 font-mono text-xs text-slate-600">
            {analysis.score_breakdown.formula_description}
          </p>

          <div className="mt-5 space-y-4">
            {analysis.score_breakdown.components.map((comp) => (
              <div key={comp.name} className="space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                  <span className="font-semibold text-slate-900">
                    {comp.name}{" "}
                    <span className="text-xs font-normal text-slate-500">
                      ({Math.round(comp.weight * 100)}% weight)
                    </span>
                  </span>
                  <span className="font-mono text-xs font-bold text-slate-800">
                    {comp.raw_score.toFixed(1)}% → +{comp.weighted_contribution.toFixed(1)} pts
                  </span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600"
                    style={{ width: `${Math.min(100, Math.max(0, comp.raw_score))}%` }}
                  />
                </div>
                <p className="text-xs text-slate-600">{comp.explanation}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Candidate & Qualifications Snapshot */}
      {resume && (
        <section
          aria-labelledby="candidate-snapshot-heading"
          className="rounded-3xl border border-blue-200 bg-gradient-to-r from-blue-50/80 via-white to-purple-50/70 p-6 shadow-sm shadow-indigo-950/5"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="candidate-snapshot-heading" className="text-lg font-bold text-slate-900">
              Extracted Candidate &amp; Qualifications Profile
            </h2>
            {resume.parsed_candidate.estimated_years_experience != null && (
              <span className="rounded-full border border-indigo-200 bg-white px-3 py-1 text-xs font-semibold text-indigo-900">
                ~{resume.parsed_candidate.estimated_years_experience} yrs estimated experience
              </span>
            )}
          </div>
          <div className="mt-4 grid gap-4 md:grid-cols-3 text-xs">
            <div className="rounded-2xl border border-indigo-100 bg-white p-4 space-y-1">
              <p className="font-bold text-slate-900">Candidate Details</p>
              <p className="text-slate-700">
                {resume.parsed_candidate.full_name || "Name not detected"}
              </p>
              {resume.parsed_candidate.email && (
                <p className="text-slate-600">{resume.parsed_candidate.email}</p>
              )}
              {resume.parsed_candidate.location && (
                <p className="text-slate-600">{resume.parsed_candidate.location}</p>
              )}
            </div>
            <div className="rounded-2xl border border-blue-100 bg-white p-4 space-y-1.5">
              <p className="font-bold text-slate-900">
                Education &amp; Qualifications ({resume.parsed_candidate.education.length})
              </p>
              {resume.parsed_candidate.education.length === 0 ? (
                <p className="text-slate-500">No education entries detected.</p>
              ) : (
                <ul className="space-y-1 text-slate-700">
                  {resume.parsed_candidate.education.slice(0, 3).map((edu, idx) => (
                    <li key={`snap-edu-${idx}`}>
                      {edu.degree ? <strong>{edu.degree}: </strong> : null}
                      {edu.raw_line}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="rounded-2xl border border-purple-100 bg-white p-4 space-y-1.5">
              <p className="font-bold text-slate-900">Experience, Projects &amp; Certifications</p>
              <p className="text-slate-700">
                {resume.parsed_candidate.experience.length} experience role(s) •{" "}
                {resume.parsed_candidate.projects.length} project(s) •{" "}
                {resume.parsed_candidate.certifications.length} certification(s)
              </p>
              {resume.parsed_candidate.experience[0]?.role && (
                <p className="text-slate-600">
                  Latest: {resume.parsed_candidate.experience[0].role}
                </p>
              )}
            </div>
          </div>
        </section>
      )}

      {/* Ethical Disclaimer */}
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-950">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
          <p>{analysis.score_breakdown.disclaimer}</p>
        </div>
      </div>

      {/* Skill Match & Evidence Matrix */}
      <section
        aria-labelledby="skill-matrix-heading"
        className="rounded-3xl border border-indigo-200/80 bg-gradient-to-b from-white to-blue-50/35 p-6 shadow-sm shadow-indigo-950/5"
      >
        <h2 id="skill-matrix-heading" className="text-lg font-bold text-slate-900">
          Skill Match &amp; Verbatim Evidence Matrix
        </h2>

        <div
          role="tablist"
          aria-label="Filter skill match results"
          className="mt-4 flex overflow-x-auto border-b border-slate-200"
        >
          {tabs.map((tab, idx) => {
            const selected = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                ref={(el) => {
                  tabRefs.current[tab.id] = el;
                }}
                type="button"
                role="tab"
                id={`tab-${tab.id}`}
                aria-selected={selected}
                tabIndex={selected ? 0 : -1}
                onClick={() => setActiveTab(tab.id)}
                onKeyDown={(e) => handleTabKeyDown(e, idx)}
                className={`relative shrink-0 whitespace-nowrap px-4 py-3 text-sm font-semibold transition-colors ${
                  selected
                    ? "border-b-2 border-indigo-600 text-indigo-800"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {tab.label}{" "}
                <span className="ml-1 rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                  {tab.count}
                </span>
              </button>
            );
          })}
        </div>

        <div
          role="tabpanel"
          aria-labelledby={`tab-${activeTab}`}
          tabIndex={0}
          className="mt-5"
        >
          {activeTab === "extra" ? (
            analysis.resume_extra_skills.length === 0 ? (
              <p className="text-sm text-slate-600">No additional skills outside the job posting.</p>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {analysis.resume_extra_skills.map((skill) => (
                  <div key={skill.slug} className="rounded-2xl border border-indigo-200/80 bg-gradient-to-br from-blue-50/80 to-indigo-50/70 p-4 text-sm">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900">{skill.canonical_name}</span>
                      <span className="rounded bg-white px-2 py-0.5 text-xs font-medium text-slate-700 border border-slate-200">
                        {skill.category}
                      </span>
                    </div>
                    {skill.evidence[0] && (
                      <p className="mt-2 text-xs text-slate-600">
                        [{skill.evidence[0].section}, p.{skill.evidence[0].page}] &ldquo;{skill.evidence[0].snippet}&rdquo;
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )
          ) : visibleSkillRows.length === 0 ? (
            <p className="text-sm text-slate-600">No skills in this category.</p>
          ) : (
            <div className="space-y-3">
              {visibleSkillRows.map((item) => {
                const badge =
                  item.match_status === "matched"
                    ? {
                        icon: CheckCircle2,
                        cls: "border-emerald-200 bg-emerald-100/80 text-emerald-950",
                        cardCls: "border-emerald-200/90 bg-gradient-to-r from-emerald-50/80 to-white",
                        label: "Matched",
                      }
                    : item.match_status === "partial"
                      ? {
                          icon: AlertTriangle,
                          cls: "border-amber-200 bg-amber-100/80 text-amber-950",
                          cardCls: "border-amber-200/90 bg-gradient-to-r from-amber-50/80 to-white",
                          label: "Partial",
                        }
                      : {
                          icon: XCircle,
                          cls: "border-rose-200 bg-rose-100/80 text-rose-950",
                          cardCls: "border-rose-200/90 bg-gradient-to-r from-rose-50/80 to-white",
                          label: "Missing",
                        };
                const StatusIcon = badge.icon;
                return (
                  <article
                    key={`${item.requirement_level}-${item.slug}`}
                    className={`rounded-2xl border p-4 shadow-2xs ${badge.cardCls}`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badge.cls}`}
                        >
                          <StatusIcon className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{badge.label}</span>
                        </span>
                        <h3 className="text-base font-bold text-slate-900">{item.skill_name}</h3>
                        <span className="rounded bg-white px-2 py-0.5 text-xs font-medium capitalize text-slate-600 border border-slate-200">
                          {item.requirement_level}
                        </span>
                        <span className="rounded bg-white px-2 py-0.5 text-xs font-mono text-slate-600 border border-slate-200">
                          {item.match_method}
                        </span>
                      </div>
                      <span className="font-mono text-xs font-semibold text-slate-700">
                        Similarity: {(item.similarity_score * 100).toFixed(0)}%
                      </span>
                    </div>

                    <p className="mt-2 text-sm text-slate-700">{item.explanation}</p>

                    {item.evidence_text && (
                      <blockquote className="mt-2.5 rounded-lg border-l-4 border-blue-600 bg-white px-3 py-2 text-xs text-slate-700">
                        <span className="font-semibold text-slate-900">
                          Evidence ({item.evidence_section}, p.{item.evidence_page}):{" "}
                        </span>
                        &ldquo;{item.evidence_text}&rdquo;
                      </blockquote>
                    )}
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* Actionable Improvement Suggestions */}
      <section
        aria-labelledby="suggestions-heading"
        className="rounded-3xl border border-purple-200/80 bg-gradient-to-b from-white to-purple-50/40 p-6 shadow-sm shadow-indigo-950/5"
      >
        <h2 id="suggestions-heading" className="flex items-center gap-2 text-lg font-bold text-slate-900">
          <Lightbulb className="h-5 w-5 text-amber-600" aria-hidden="true" />
          <span>Actionable Resume Improvement Suggestions</span>
        </h2>

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {analysis.improvement_suggestions.map((sug, index) => {
            const cardTone =
              sug.priority === "high"
                ? "border-rose-200 bg-gradient-to-br from-rose-50/80 via-white to-orange-50/50"
                : sug.priority === "medium"
                  ? "border-amber-200 bg-gradient-to-br from-amber-50/80 via-white to-yellow-50/50"
                  : "border-indigo-200 bg-gradient-to-br from-blue-50/80 via-white to-purple-50/60";
            const pill =
              sug.priority === "high"
                ? "bg-rose-100 text-rose-900"
                : sug.priority === "medium"
                  ? "bg-amber-100 text-amber-900"
                  : "bg-indigo-100 text-indigo-900";
            return (
              <article
                key={`${sug.category}-${index}`}
                className={`flex flex-col justify-between rounded-2xl border p-5 shadow-2xs ${cardTone}`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${pill}`}>
                      {sug.priority} priority
                    </span>
                    <span className="text-xs font-mono text-slate-500">{sug.category}</span>
                  </div>
                  <h3 className="mt-2.5 text-base font-bold text-slate-900">{sug.title}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{sug.rationale}</p>
                  <p className="mt-3 rounded-lg bg-white p-3 text-xs leading-relaxed text-slate-800 border border-slate-200">
                    <span className="font-semibold text-blue-800">Recommended action: </span>
                    {sug.action_step}
                  </p>
                </div>
                {sug.related_skills.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {sug.related_skills.map((sk) => (
                      <span
                        key={sk}
                        className="rounded bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700 border border-slate-200"
                      >
                        {sk}
                      </span>
                    ))}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      </section>
    </div>
  );
}
