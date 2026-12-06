"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { FileSearch, LogOut, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

export function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  const handleLogout = () => {
    logout();
    router.push("/auth");
  };

  const navLinks = [
    { href: "/", label: "Overview" },
    { href: "/dashboard", label: "Analyzer Workspace" },
    { href: "/taxonomy", label: "Skill Taxonomy" },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-blue-100/90 bg-white/90 shadow-xs backdrop-blur-md">
      <a href="#main-content" className="skip-link visually-hidden">
        Skip to main content
      </a>
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="flex items-center gap-3 rounded-xl py-0.5 text-slate-900 no-underline hover:opacity-95"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-indigo-600 to-purple-600 text-white shadow-sm shadow-indigo-500/30">
            <FileSearch className="h-5 w-5" aria-hidden="true" />
          </span>
          <span className="flex flex-col leading-tight">
            <span className="text-base font-extrabold tracking-tight text-slate-900">
              SkillLens AI
            </span>
            <span className="text-[11px] font-medium text-slate-500">
              Explainable Resume Analyzer
            </span>
          </span>
        </Link>

        <nav aria-label="Primary" className="flex items-center gap-1.5 sm:gap-2">
          {navLinks.map((item) => {
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`inline-flex min-h-10 items-center rounded-xl px-3.5 py-2 text-sm transition-colors ${
                  active
                    ? "bg-gradient-to-r from-blue-50 to-purple-50 font-semibold text-indigo-800 ring-1 ring-indigo-200/80"
                    : "font-medium text-slate-600 hover:bg-blue-50/70 hover:text-slate-900"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <div className="hidden items-center gap-2 rounded-full border border-indigo-100 bg-blue-50/70 px-3.5 py-1.5 text-xs text-slate-700 sm:inline-flex">
                <ShieldCheck className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                <span className="max-w-44 truncate font-semibold text-slate-800">
                  {user.full_name || user.email}
                </span>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-semibold text-slate-700 shadow-xs hover:bg-slate-50"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                <span>Sign out</span>
              </button>
            </>
          ) : (
            <Link
              href="/auth"
              className="btn-gradient inline-flex min-h-10 items-center rounded-xl px-4 py-2 text-sm font-semibold"
            >
              Sign in / Get started
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
