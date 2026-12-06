"use client";

import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  FileCheck2,
  FileText,
  Layers,
  ShieldAlert,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { ScoreRing } from "@/components/ScoreRing";

const FEATURES = [
  {
    icon: FileText,
    title: "Layout-Aware PDF Extraction",
    description:
      "Extracts candidate details, sections, and page-level reading order via PyMuPDF with scanned-PDF diagnostics.",
    cardClass: "border-blue-200 bg-gradient-to-br from-blue-50/90 via-white to-sky-50/80",
    iconClass: "bg-gradient-to-br from-blue-600 to-cyan-600 text-white shadow-xs",
  },
  {
    icon: Layers,
    title: "ESCO-Aligned Skill Taxonomy",
    description:
      "Normalizes technical, tool, domain, certification, and soft skills against 72 controlled occupational entries.",
    cardClass: "border-indigo-200 bg-gradient-to-br from-indigo-50/90 via-white to-blue-50/80",
    iconClass: "bg-gradient-to-br from-indigo-600 to-blue-600 text-white shadow-xs",
  },
  {
    icon: FileCheck2,
    title: "Evidence-Backed Extraction",
    description:
      "Every extracted skill cites the exact page number, resume section, matched phrase, and verbatim snippet.",
    cardClass: "border-purple-200 bg-gradient-to-br from-purple-50/90 via-white to-indigo-50/80",
    iconClass: "bg-gradient-to-br from-purple-600 to-indigo-600 text-white shadow-xs",
  },
  {
    icon: Sparkles,
    title: "Hybrid Semantic + Lexical Scoring",
    description:
      "Combines required/preferred coverage, Sentence Transformer embeddings, and TF-IDF overlap with clear weights.",
    cardClass: "border-violet-200 bg-gradient-to-br from-violet-50/90 via-white to-fuchsia-50/70",
    iconClass: "bg-gradient-to-br from-violet-600 to-purple-600 text-white shadow-xs",
  },
];

const SCORE_ITEMS = [
  {
    label: "Required Skills",
    weight: "40%",
    note: "Full + partial credit",
    boxClass: "border-blue-200 bg-gradient-to-b from-blue-50/90 to-white",
    barClass: "bg-blue-600",
    iconColor: "text-blue-700",
  },
  {
    label: "Semantic Similarity",
    weight: "25%",
    note: "Transformer embeddings",
    boxClass: "border-indigo-200 bg-gradient-to-b from-indigo-50/90 to-white",
    barClass: "bg-indigo-600",
    iconColor: "text-indigo-700",
  },
  {
    label: "TF-IDF Overlap",
    weight: "15%",
    note: "Domain keywords",
    boxClass: "border-purple-200 bg-gradient-to-b from-purple-50/90 to-white",
    barClass: "bg-purple-600",
    iconColor: "text-purple-700",
  },
  {
    label: "Preferred & Soft",
    weight: "10%",
    note: "Bonus + interpersonal",
    boxClass: "border-violet-200 bg-gradient-to-b from-violet-50/90 to-white",
    barClass: "bg-violet-600",
    iconColor: "text-violet-700",
  },
  {
    label: "Experience & Edu",
    weight: "10%",
    note: "Years & degree cues",
    boxClass: "border-cyan-200 bg-gradient-to-b from-cyan-50/90 to-white",
    barClass: "bg-cyan-600",
    iconColor: "text-cyan-700",
  },
];

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-8 sm:px-6 lg:px-8">
      {/* Balanced Two-Column Hero */}
      <section className="overflow-hidden rounded-3xl border border-blue-200/80 bg-gradient-to-br from-white via-blue-50/60 to-purple-50/70 shadow-md shadow-indigo-950/5">
        <div className="h-1.5 w-full bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600" />
        <div className="grid gap-8 p-6 sm:p-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-gradient-to-r from-blue-100/80 to-purple-100/80 px-3.5 py-1 text-xs font-semibold text-indigo-900">
              <span>Explainable NLP &amp; Career Analytics</span>
            </div>

            <h1 className="text-3xl font-extrabold leading-tight tracking-tight text-slate-900 sm:text-4xl lg:text-[2.75rem]">
              Understand how your resume matches a job — with{" "}
              <span className="bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 bg-clip-text text-transparent">
                transparent evidence
              </span>
              .
            </h1>

            <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-700 sm:text-lg">
              Upload your PDF resume, analyze target job descriptions, inspect exact text
              snippets behind every extracted skill, spot missing or partial qualifications,
              and export structured PDF, Markdown, or JSON reports.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3.5">
              <Link
                href={user ? "/dashboard" : "/auth"}
                className="btn-gradient inline-flex min-h-12 items-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold sm:text-base"
              >
                <span>{user ? "Open Analyzer Workspace" : "Sign in to Analyze Resume"}</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/taxonomy"
                className="inline-flex min-h-12 items-center gap-2 rounded-xl border border-indigo-200 bg-gradient-to-r from-blue-50 to-indigo-50 px-5 py-3 text-sm font-semibold text-indigo-900 shadow-xs hover:from-blue-100 hover:to-indigo-100 sm:text-base"
              >
                <BookOpen className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                <span>Explore Skill Taxonomy</span>
              </Link>
            </div>

            <div className="mt-6 rounded-2xl border border-amber-300/80 bg-gradient-to-r from-amber-50 to-orange-50/70 p-3.5 text-xs text-amber-950 sm:text-sm">
              <div className="flex items-start gap-2.5">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                <p className="leading-relaxed">
                  <span className="font-semibold">Honest, Evidence-Based Design:</span> Helps
                  you tailor your resume with clear evidence. Does not predict hiring outcomes or
                  guarantee ATS acceptance.
                </p>
              </div>
            </div>
          </div>

          {/* Right Column: Sample Output Preview */}
          <aside
            aria-label="Sample explainable match preview"
            className="rounded-2xl border border-indigo-200/90 bg-gradient-to-br from-blue-100/70 via-indigo-50/80 to-purple-100/70 p-5 shadow-sm lg:col-span-5"
          >
            <div className="flex items-center justify-between gap-2 border-b border-indigo-200/80 pb-3.5">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-indigo-700">
                  Sample Output Preview
                </p>
                <p className="text-sm font-bold text-slate-900">
                  Backend Python &amp; AI Engineer
                </p>
              </div>
              <span className="rounded-lg border border-indigo-200 bg-gradient-to-r from-blue-600 to-purple-600 px-2.5 py-1 font-mono text-[11px] font-semibold text-white shadow-2xs">
                PDF / MD / JSON
              </span>
            </div>

            <div className="mt-4 grid items-center gap-4 sm:grid-cols-[auto_1fr]">
              <div className="flex justify-center rounded-2xl border border-indigo-200/80 bg-gradient-to-b from-white to-blue-50/70 px-4 py-3 shadow-xs">
                <ScoreRing score={84.2} label="Sample Fit" size="sm" />
              </div>
              <div className="space-y-2 text-xs">
                <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-emerald-950 shadow-2xs">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
                  <span>
                    <strong>Matched:</strong> Python, FastAPI, PostgreSQL
                  </span>
                </div>
                <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-amber-950 shadow-2xs">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
                  <span>
                    <strong>Partial:</strong> Kubernetes (via Docker)
                  </span>
                </div>
                <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-rose-950 shadow-2xs">
                  <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-700" aria-hidden="true" />
                  <span>
                    <strong>Missing:</strong> Amazon Web Services (AWS)
                  </span>
                </div>
              </div>
            </div>

            <blockquote className="mt-4 rounded-xl border border-blue-200 border-l-4 border-l-indigo-600 bg-gradient-to-r from-white to-blue-50/70 p-3.5 text-xs leading-relaxed text-slate-700 shadow-xs">
              <span className="font-semibold text-indigo-900">
                Evidence [Experience, p.1, exact]:
              </span>{" "}
              &ldquo;Built FastAPI REST APIs backed by PostgreSQL serving 15,000+ monthly
              requests with 38% lower latency.&rdquo;
            </blockquote>
          </aside>
        </div>
      </section>

      {/* Core Capabilities */}
      <section aria-labelledby="capabilities-heading">
        <h2
          id="capabilities-heading"
          className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl"
        >
          Core Capabilities
        </h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <article
                key={feat.title}
                className={`flex flex-col rounded-2xl border p-5 shadow-sm shadow-indigo-950/5 ${feat.cardClass}`}
              >
                <div className={`mb-3 flex h-10 w-10 items-center justify-center rounded-xl ${feat.iconClass}`}>
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="text-base font-bold text-slate-900">{feat.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-700">{feat.description}</p>
              </article>
            );
          })}
        </div>
      </section>

      {/* Transparent Scoring Formula */}
      <section
        className="rounded-3xl border border-blue-200/80 bg-gradient-to-br from-white via-blue-50/40 to-purple-50/50 p-6 shadow-sm shadow-indigo-950/5 sm:p-8"
        aria-labelledby="scoring-heading"
      >
        <h2 id="scoring-heading" className="text-xl font-extrabold tracking-tight text-slate-900">
          Transparent Match Scoring Formula
        </h2>
        <p className="mt-1.5 text-sm text-slate-600">
          Every overall match score is decomposed into five inspectable components rather than an
          opaque black box:
        </p>
        <ul className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {SCORE_ITEMS.map((item) => (
            <li
              key={item.label}
              className={`overflow-hidden rounded-2xl border shadow-2xs ${item.boxClass}`}
            >
              <div className={`h-1 w-full ${item.barClass}`} />
              <div className="p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                    {item.label}
                  </span>
                  <CheckCircle2 className={`h-4 w-4 ${item.iconColor}`} aria-hidden="true" />
                </div>
                <p className="mt-1.5 bg-gradient-to-r from-blue-700 to-purple-700 bg-clip-text text-2xl font-extrabold text-transparent">
                  {item.weight}
                </p>
                <p className="mt-0.5 text-xs text-slate-600">{item.note}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
