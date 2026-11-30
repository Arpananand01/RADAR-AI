"use client";

import { Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { DashboardSectionCard } from "@/components/DashboardSectionCard";
import { DASHBOARD_SECTIONS } from "@/components/Sidebar";

function ResultsDashboardContent() {
  const searchParams = useSearchParams();
  const category = searchParams.get("category")?.trim() || "";
  const city = searchParams.get("city")?.trim() || "";
  const audience = searchParams.get("audience")?.trim() || "";
  const status = searchParams.get("status")?.trim() || "";

  const submittedScope =
    category && city && audience
      ? {
          product_category: category,
          target_city: city,
          target_audience: audience,
        }
      : null;

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-indigo-600">
              Intelligence Dashboard
            </p>
            <h2 className="mt-1 text-lg font-semibold text-slate-900 sm:text-xl">
              {submittedScope
                ? `${submittedScope.product_category} · ${submittedScope.target_city}`
                : "Research Results"}
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              {submittedScope
                ? `Target Audience: ${submittedScope.target_audience}`
                : "No research scope selected yet. Start a new research study to define your target market."}
            </p>
          </div>

          <Link
            href="/"
            className="inline-flex w-fit items-center justify-center rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 hover:text-slate-900"
          >
            ← New Research
          </Link>
        </div>

        {status === "phase_1_stub" && (
          <div
            role="status"
            className="mt-4 rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-3 text-sm text-indigo-900"
          >
            Backend connection verified. Market analysis pipeline (Research
            Orchestrator, Scrapingdog, and LLM) will be enabled in a future
            phase.
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {DASHBOARD_SECTIONS.map((section) => (
          <DashboardSectionCard
            key={section.id}
            section={section}
            submittedScope={submittedScope}
          />
        ))}
      </div>
    </div>
  );
}

export default function ResultsPage() {
  return (
    <AppShell>
      <Suspense
        fallback={
          <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
            Loading research dashboard...
          </div>
        }
      >
        <ResultsDashboardContent />
      </Suspense>
    </AppShell>
  );
}
