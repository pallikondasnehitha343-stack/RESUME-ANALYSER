"use client";

import React, { useEffect, useMemo, useState } from "react";
import { ExternalLink, Search as SearchIcon } from "lucide-react";
import { api } from "@/lib/api";
import type { TaxonomySkill } from "@/lib/types";

const CATEGORIES = [
  { value: "all", label: "All categories" },
  { value: "technical", label: "Technical" },
  { value: "tool", label: "Tools & Cloud" },
  { value: "domain", label: "Domain & Methods" },
  { value: "soft", label: "Soft Skills" },
  { value: "certification", label: "Certifications" },
];

const CATEGORY_CARD_STYLE: Record<
  string,
  { card: string; badge: string; accent: string }
> = {
  technical: {
    card: "border-blue-200 bg-gradient-to-br from-blue-50/85 via-white to-sky-50/70",
    badge: "bg-blue-100 text-blue-900",
    accent: "bg-blue-600",
  },
  tool: {
    card: "border-indigo-200 bg-gradient-to-br from-indigo-50/85 via-white to-blue-50/70",
    badge: "bg-indigo-100 text-indigo-900",
    accent: "bg-indigo-600",
  },
  domain: {
    card: "border-purple-200 bg-gradient-to-br from-purple-50/85 via-white to-violet-50/70",
    badge: "bg-purple-100 text-purple-900",
    accent: "bg-purple-600",
  },
  soft: {
    card: "border-teal-200 bg-gradient-to-br from-teal-50/85 via-white to-emerald-50/70",
    badge: "bg-teal-100 text-teal-900",
    accent: "bg-teal-600",
  },
  certification: {
    card: "border-amber-200 bg-gradient-to-br from-amber-50/85 via-white to-orange-50/70",
    badge: "bg-amber-100 text-amber-900",
    accent: "bg-amber-600",
  },
};

export default function TaxonomyPage() {
  const [skills, setSkills] = useState<TaxonomySkill[]>([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listTaxonomy()
      .then(setSkills)
      .catch(() => setError("Unable to load skill taxonomy from the backend API."))
      .finally(() => setLoading(false));
  }, []);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return skills.filter((item) => {
      if (category !== "all" && item.category !== category) return false;
      if (!q) return true;
      return (
        item.canonical_name.toLowerCase().includes(q) ||
        item.subcategory.toLowerCase().includes(q) ||
        item.aliases.some((a) => a.toLowerCase().includes(q))
      );
    });
  }, [skills, query, category]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="max-w-3xl">
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-900">
          Controlled{" "}
          <span className="bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 bg-clip-text text-transparent">
            ESCO-Aligned
          </span>{" "}
          Skill Taxonomy
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-700">
          Every extracted skill is normalized to a canonical occupational concept and alias list so
          resume parsing stays auditable, consistent, and free of black-box guesses.
        </p>
      </div>

      <search className="mt-8 block overflow-hidden rounded-2xl border border-indigo-200/80 bg-gradient-to-r from-white via-blue-50/60 to-purple-50/60 shadow-sm shadow-indigo-950/5">
        <div className="h-1 w-full bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600" />
        <form
          onSubmit={(e) => e.preventDefault()}
          className="flex flex-col gap-5 p-6"
          aria-label="Filter skill taxonomy"
        >
          <div className="flex flex-col gap-1.5">
            <label htmlFor="taxonomy-search" className="text-sm font-semibold text-slate-800">
              Search skill name or alias
            </label>
            <div className="relative">
              <SearchIcon
                className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-indigo-500"
                aria-hidden="true"
              />
              <input
                id="taxonomy-search"
                name="q"
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                placeholder="e.g., FastAPI, Kubernetes, NLP, Communication..."
                className="min-h-12 w-full rounded-xl border border-indigo-200 bg-white pl-10 pr-4 text-slate-900"
              />
            </div>
          </div>

          <fieldset>
            <legend className="text-sm font-semibold text-slate-800">Skill category</legend>
            <div className="mt-2 flex flex-wrap gap-3">
              {CATEGORIES.map((cat) => (
                <label
                  key={cat.value}
                  className={`inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-xl border px-3.5 py-1.5 text-sm font-semibold transition-colors ${
                    category === cat.value
                      ? "border-indigo-400 bg-gradient-to-r from-blue-100 to-purple-100 text-indigo-900"
                      : "border-indigo-100 bg-white/90 text-slate-700 hover:bg-blue-50"
                  }`}
                >
                  <input
                    type="radio"
                    name="category"
                    value={cat.value}
                    checked={category === cat.value}
                    onChange={(e) => setCategory(e.target.value)}
                    className="h-4 w-4 accent-indigo-600"
                  />
                  <span>{cat.label}</span>
                </label>
              ))}
            </div>
          </fieldset>
        </form>
      </search>

      <div className="mt-6" aria-live="polite">
        {loading ? (
          <p className="text-sm text-slate-600">Loading controlled skill catalog...</p>
        ) : error ? (
          <p
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
          >
            {error}
          </p>
        ) : (
          <>
            <p className="mb-4 text-sm font-semibold text-slate-700">
              Showing {filtered.length} of {skills.length} standardized skills
            </p>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {filtered.map((item) => {
                const style = CATEGORY_CARD_STYLE[item.category] ?? CATEGORY_CARD_STYLE.technical;
                return (
                  <article
                    key={item.id}
                    className={`flex flex-col justify-between overflow-hidden rounded-2xl border shadow-sm shadow-indigo-950/5 ${style.card}`}
                  >
                    <div className={`h-1 w-full ${style.accent}`} />
                    <div className="flex flex-1 flex-col justify-between p-5">
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <h2 className="text-base font-bold text-slate-900">
                            {item.canonical_name}
                          </h2>
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${style.badge}`}
                          >
                            {item.category}
                          </span>
                        </div>
                        {item.description && (
                          <p className="mt-2 text-xs leading-relaxed text-slate-700">
                            {item.description}
                          </p>
                        )}
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {item.aliases.slice(0, 6).map((alias) => (
                            <span
                              key={alias}
                              className="rounded-md border border-indigo-100 bg-white/90 px-2 py-0.5 font-mono text-[11px] text-indigo-900"
                            >
                              {alias}
                            </span>
                          ))}
                        </div>
                      </div>
                      {item.esco_uri && (
                        <div className="mt-4 border-t border-indigo-100/80 pt-2.5 text-[11px] text-slate-600">
                          <span className="inline-flex items-center gap-1 font-mono">
                            <ExternalLink className="h-3 w-3 text-indigo-600" aria-hidden="true" />
                            {item.esco_uri.replace("http://data.europa.eu/", "esco:")}
                          </span>
                        </div>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
