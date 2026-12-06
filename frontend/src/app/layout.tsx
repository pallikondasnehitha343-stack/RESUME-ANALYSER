import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/components/AuthProvider";
import { Navbar } from "@/components/Navbar";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "SkillLens AI | Explainable Resume Analyzer & Job Matcher",
  description:
    "AI-powered resume analyzer with ESCO-aligned explainable skill extraction, semantic job matching, evidence snippets, and downloadable reports.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="flex min-h-screen flex-col text-slate-900">
        <AuthProvider>
          <Navbar />
          <main id="main-content" tabIndex={-1} className="flex-1">
            {children}
          </main>
          <footer className="border-t border-blue-100 bg-white/90 py-6 text-xs text-slate-600 backdrop-blur">
            <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
              <p className="font-semibold text-slate-800">
                SkillLens AI — Explainable Skill Extraction &amp; Intelligent Job Matching
              </p>
              <p>
                Guidance tool for resume tailoring only. Does not predict hiring outcomes or guarantee ATS acceptance.
              </p>
            </div>
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
