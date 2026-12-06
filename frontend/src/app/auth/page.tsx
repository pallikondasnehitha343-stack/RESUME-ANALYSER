"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, Eye, EyeOff, Lock, Mail, Sparkles, User } from "lucide-react";
import { ApiError, api } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import type { HealthStatus } from "@/lib/types";

export default function AuthPage() {
  const { user, setSession } = useAuth();
  const router = useRouter();

  const [mode, setMode] = useState<"login" | "signup">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);

  const errorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (user) {
      router.replace("/dashboard");
    }
  }, [user, router]);

  useEffect(() => {
    api.health().then(setHealth).catch(() => null);
  }, []);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !password) {
      setError("Please enter both your email address and password.");
      errorRef.current?.focus();
      return;
    }
    if (mode === "signup" && password.length < 8) {
      setError("Password must be at least 8 characters long.");
      errorRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      const result =
        mode === "signup"
          ? await api.signup(email.trim(), password, fullName.trim())
          : await api.login(email.trim(), password);
      setSession(result.access_token, result.user);
      router.push("/dashboard");
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Unable to connect to the authentication service.";
      setError(msg);
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickDemo = async () => {
    setError(null);
    setSubmitting(true);
    const demoEmail = "demo.reviewer@skilllens.local";
    const demoPass = "DemoReviewer123!";
    try {
      const loggedIn = await api.login(demoEmail, demoPass);
      setSession(loggedIn.access_token, loggedIn.user);
      router.push("/dashboard");
    } catch {
      try {
        const signedUp = await api.signup(demoEmail, demoPass, "Demo Reviewer");
        setSession(signedUp.access_token, signedUp.user);
        router.push("/dashboard");
      } catch (err) {
        setError(
          err instanceof ApiError
            ? err.message
            : "Could not sign in with quick demo account."
        );
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto flex max-w-md flex-col px-4 py-10 sm:px-6">
      <div className="overflow-hidden rounded-3xl border border-indigo-200/80 bg-gradient-to-b from-white via-blue-50/45 to-purple-50/55 shadow-md shadow-indigo-950/5">
        <div className="h-1.5 w-full bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600" />
        <div className="p-7 sm:p-8">
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
          {mode === "login" ? "Sign in to SkillLens AI" : "Create your account"}
        </h1>
        <p className="mt-1.5 text-sm text-slate-600">
          {mode === "login"
            ? "Access your saved PDF resumes, job descriptions, and analysis reports."
            : "Register to securely upload resumes and track job match analyses."}
        </p>

        {health && (
          <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
            Auth:{" "}
            <span className="font-semibold text-slate-800">
              {health.auth_mode === "supabase" ? "Supabase Auth" : "Local Dev JWT"}
            </span>{" "}
            • DB:{" "}
            <span className="font-semibold text-slate-800">
              {health.database_mode === "supabase_postgres"
                ? "Supabase PostgreSQL"
                : "Local SQLite Dev"}
            </span>
          </div>
        )}

        {health?.auth_mode === "local_dev_fallback" && (
          <button
            type="button"
            disabled={submitting}
            onClick={handleQuickDemo}
            className="mt-4 inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-xl border border-indigo-200 bg-gradient-to-r from-blue-50 to-purple-50 px-4 py-2 text-sm font-semibold text-indigo-800 hover:from-blue-100 hover:to-purple-100 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4 text-purple-700" aria-hidden="true" />
            <span>One-Click Reviewer Demo Sign-In</span>
          </button>
        )}

        <div
          className="mt-5 flex rounded-xl border border-slate-200 bg-slate-100 p-1"
          role="group"
          aria-label="Authentication mode"
        >
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError(null);
            }}
            className={`min-h-10 flex-1 rounded-lg text-sm font-semibold transition-colors ${
              mode === "login"
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Sign in
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("signup");
              setError(null);
            }}
            className={`min-h-10 flex-1 rounded-lg text-sm font-semibold transition-colors ${
              mode === "signup"
                ? "bg-white text-slate-900 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Create account
          </button>
        </div>

        {error && (
          <div
            ref={errorRef}
            tabIndex={-1}
            role="alert"
            aria-live="assertive"
            className="mt-5 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} method="POST" className="mt-5 space-y-4" noValidate>
          {mode === "signup" && (
            <div className="flex flex-col gap-1.5">
              <label htmlFor="full-name" className="text-sm font-semibold text-slate-800">
                Full name
              </label>
              <div className="relative">
                <User
                  className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400"
                  aria-hidden="true"
                />
                <input
                  id="full-name"
                  name="full_name"
                  type="text"
                  autoComplete="name"
                  value={fullName}
                  onChange={(e) => {
                    setFullName(e.target.value);
                    if (error) setError(null);
                  }}
                  className="min-h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-slate-900"
                  placeholder="Priya Nair"
                />
              </div>
            </div>
          )}

          <div className="flex flex-col gap-1.5">
            <label htmlFor="email" className="text-sm font-semibold text-slate-800">
              Email address <span className="text-rose-700" aria-hidden="true">*</span>
            </label>
            <div className="relative">
              <Mail
                className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400"
                aria-hidden="true"
              />
              <input
                id="email"
                name="email"
                type="email"
                required
                autoComplete="email"
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (error) setError(null);
                }}
                className="min-h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-slate-900"
                placeholder="you@example.com"
              />
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between">
              <label htmlFor="password" className="text-sm font-semibold text-slate-800">
                Password <span className="text-rose-700" aria-hidden="true">*</span>
              </label>
              <button
                type="button"
                aria-pressed={showPassword}
                aria-label={showPassword ? "Hide password" : "Show password"}
                onClick={() => setShowPassword((prev) => !prev)}
                className="inline-flex min-h-8 items-center gap-1 rounded px-2 text-xs font-medium text-blue-700 hover:bg-blue-50"
              >
                {showPassword ? (
                  <>
                    <EyeOff className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Hide</span>
                  </>
                ) : (
                  <>
                    <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Show</span>
                  </>
                )}
              </button>
            </div>
            <div className="relative">
              <Lock
                className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400"
                aria-hidden="true"
              />
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                required
                minLength={mode === "signup" ? 8 : 1}
                autoComplete={mode === "signup" ? "new-password" : "current-password"}
                aria-describedby="password-help"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (error) setError(null);
                }}
                className="min-h-12 w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3 text-slate-900"
              />
            </div>
            <p id="password-help" className="text-xs text-slate-500">
              {mode === "signup" ? "Must be at least 8 characters." : "Enter your account password."}
            </p>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="btn-gradient inline-flex min-h-12 w-full items-center justify-center rounded-xl px-5 py-3 text-base font-semibold disabled:opacity-60"
          >
            {submitting ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
        </div>
      </div>
    </div>
  );
}
