"use client";

import React, { useId } from "react";

interface ScoreRingProps {
  score: number;
  label?: string;
  size?: "sm" | "md";
}

export function ScoreRing({ score, label = "Overall Match", size = "md" }: ScoreRingProps) {
  const clamped = Math.max(0, Math.min(100, score));
  const gradientId = useId();
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  const tone =
    clamped >= 75
      ? {
          gradStart: "#2563eb",
          gradEnd: "#7c3aed",
          text: "text-indigo-800",
          badge: "Strong Alignment",
          bg: "bg-indigo-50 border border-indigo-200/80",
        }
      : clamped >= 50
        ? {
            gradStart: "#d97706",
            gradEnd: "#ea580c",
            text: "text-amber-800",
            badge: "Moderate Alignment",
            bg: "bg-amber-50 border border-amber-200/80",
          }
        : {
            gradStart: "#e11d48",
            gradEnd: "#be123c",
            text: "text-rose-800",
            badge: "Needs Tailoring",
            bg: "bg-rose-50 border border-rose-200/80",
          };

  const boxSize = size === "sm" ? "h-28 w-28" : "h-36 w-36";
  const numSize = size === "sm" ? "text-2xl" : "text-3xl";
  const labelSize = size === "sm" ? "text-[10px]" : "text-[11px]";

  return (
    <div className="flex flex-col items-center justify-center gap-2.5">
      <div className={`relative flex ${boxSize} items-center justify-center`}>
        <svg
          className={`${boxSize} -rotate-90`}
          viewBox="0 0 128 128"
          role="img"
          aria-label={`${label}: ${clamped.toFixed(1)} percent`}
        >
          <defs>
            <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor={tone.gradStart} />
              <stop offset="100%" stopColor={tone.gradEnd} />
            </linearGradient>
          </defs>
          <circle
            cx="64"
            cy="64"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="11"
          />
          <circle
            cx="64"
            cy="64"
            r={radius}
            fill="none"
            stroke={`url(#${gradientId})`}
            strokeWidth="11"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className={`${numSize} font-extrabold tracking-tight tabular-nums ${tone.text}`}>
            {clamped.toFixed(1)}%
          </span>
          <span className={`${labelSize} font-semibold uppercase tracking-wider text-slate-500`}>
            {label}
          </span>
        </div>
      </div>
      <span className={`rounded-full px-3 py-1 text-xs font-semibold ${tone.bg} ${tone.text}`}>
        {tone.badge}
      </span>
    </div>
  );
}
