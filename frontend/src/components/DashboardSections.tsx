"use client";

import type { ReactNode } from "react";
import {
  HorizontalBarChart,
  OpportunityScoreGauge,
  TrendLineChart,
  type BarDatum,
  type TrendPoint,
} from "@/components/Charts";
import type {
  NormalizedModuleEntry,
  ReportResponse,
  ResearchJobResults,
} from "@/lib/api";

function getPayloadItems(mod?: NormalizedModuleEntry): Record<string, unknown>[] {
  const payload = mod?.normalized_data?.payload;
  if (!payload) return [];
  if (Array.isArray(payload.items)) {
    return payload.items.filter(
      (i): i is Record<string, unknown> => Boolean(i && typeof i === "object")
    );
  }
  if (Array.isArray(payload.results)) {
    return payload.results.filter(
      (i): i is Record<string, unknown> => Boolean(i && typeof i === "object")
    );
  }
  return [];
}

function UnavailableBox({
  title = "Data Unavailable",
  reason,
}: {
  title?: string;
  reason: string;
}) {
  return (
    <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50/70 p-4">
      <p className="text-sm font-medium text-slate-800">{title}</p>
      <p className="mt-1 text-xs leading-relaxed text-slate-500">{reason}</p>
    </div>
  );
}

function SectionShell({
  id,
  title,
  subtitle,
  badge,
  span = "half",
  children,
}: {
  id: string;
  title: string;
  subtitle: string;
  badge: { label: string; tone: "neutral" | "success" | "warn" | "error" };
  span?: "full" | "half";
  children: ReactNode;
}) {
  const badgeStyles = {
    neutral: "border-slate-200 bg-slate-50 text-slate-600",
    success: "border-emerald-200 bg-emerald-50 text-emerald-700",
    warn: "border-amber-200 bg-amber-50 text-amber-800",
    error: "border-rose-200 bg-rose-50 text-rose-700",
  }[badge.tone];

  return (
    <section
      id={id}
      aria-labelledby={`${id}-title`}
      className={`scroll-mt-20 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6 ${
        span === "full" ? "lg:col-span-2" : ""
      }`}
    >
      <div className="flex flex-col gap-2 border-b border-slate-100 pb-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h3 id={`${id}-title`} className="text-base font-semibold text-slate-900">
            {title}
          </h3>
          <p className="mt-0.5 text-sm text-slate-500">{subtitle}</p>
        </div>
        <span
          className={`inline-flex w-fit shrink-0 items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${badgeStyles}`}
        >
          {badge.label}
        </span>
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}

function moduleFailureOrMissingReason(
  mod: NormalizedModuleEntry | undefined,
  fallbackLabel: string
): string {
  if (!mod) return `${fallbackLabel} has not run yet.`;
  if (mod.status === "failed") {
    return `${fallbackLabel} failed: ${mod.error || "Unknown module error."}`;
  }
  if (mod.status === "not_configured") {
    return `${fallbackLabel} is awaiting Scrapingdog endpoint configuration; no fabricated data was generated.`;
  }
  if (!mod.data_available) {
    return `${fallbackLabel} returned zero records for this query.`;
  }
  return "";
}

export function ResearchDashboardSections({
  results,
  report,
}: {
  results: ResearchJobResults;
  report: ReportResponse | null;
}) {
  const modules = results.normalized_data?.modules ?? {};
  const metrics = results.metrics;
  const scoring = results.opportunity_scoring;
  const sufficiency = metrics?.data_sufficiency;

  const demandMod = modules.demand_analysis;
  const searchCompMod = modules.competitor_discovery;
  const localCompMod = modules.local_competition;
  const blinkitMod = modules.product_intelligence;
  const instamartMod = modules.cross_platform_intelligence;
  const painMod = modules.customer_pain_analysis;

  // Extract structured items when modules have real data
  const demandItems = getPayloadItems(demandMod);
  const trendPoints: TrendPoint[] = demandItems
    .map((item) => {
      const label = String(item.date ?? item.label ?? item.term ?? "").trim();
      const rawVal = item.value ?? item.interest ?? item.score;
      const num = typeof rawVal === "number" ? rawVal : Number(rawVal);
      return label && Number.isFinite(num) ? { label, value: num } : null;
    })
    .filter((p): p is TrendPoint => p !== null);

  const searchCompItems = getPayloadItems(searchCompMod);
  const localCompItems = getPayloadItems(localCompMod);
  const blinkitItems = getPayloadItems(blinkitMod);
  const instamartItems = getPayloadItems(instamartMod);
  const painItems = getPayloadItems(painMod);

  const competitorBars: BarDatum[] = [];
  if (metrics?.competition_metrics?.online_competitor_count !== null) {
    competitorBars.push({
      label: "Google Search Competitors",
      value: metrics.competition_metrics.online_competitor_count ?? 0,
      colorClass: "bg-indigo-600",
    });
  }
  if (metrics?.competition_metrics?.local_competitor_count !== null) {
    competitorBars.push({
      label: "Google Maps Local Competitors",
      value: metrics.competition_metrics.local_competitor_count ?? 0,
      colorClass: "bg-sky-600",
    });
  }

  const productBars: BarDatum[] = [];
  if (metrics?.product_metrics?.primary_platform_product_count !== null) {
    productBars.push({
      label: "Blinkit Listings",
      value: metrics.product_metrics.primary_platform_product_count ?? 0,
      colorClass: "bg-amber-500",
    });
  }
  if (metrics?.product_metrics?.cross_platform_product_count !== null) {
    productBars.push({
      label: "Instamart Listings",
      value: metrics.product_metrics.cross_platform_product_count ?? 0,
      colorClass: "bg-orange-500",
    });
  }

  // Categorized feedback counts if payload contains category field
  const feedbackCategoryCounts = new Map<string, number>();
  for (const item of painItems) {
    const cat = String(
      item.category ?? item.sentiment ?? item.topic ?? ""
    ).trim();
    if (cat) {
      feedbackCategoryCounts.set(cat, (feedbackCategoryCounts.get(cat) ?? 0) + 1);
    }
  }
  const feedbackBars: BarDatum[] = Array.from(
    feedbackCategoryCounts.entries()
  ).map(([label, value]) => ({
    label,
    value,
    colorClass: "bg-rose-500",
  }));

  const dimensionBars: BarDatum[] = scoring
    ? Object.entries(scoring.dimensions)
        .filter(([, dim]) => dim.score !== null)
        .map(([key, dim]) => ({
          label: key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
          value: dim.score ?? 0,
          max: 100,
          hint: `weight ${Math.round(dim.weight * 100)}%`,
          colorClass: "bg-indigo-600",
        }))
    : [];

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* A. Research Overview */}
      <SectionShell
        id="research-overview"
        title="Research Overview"
        subtitle="Scope, pipeline execution status, data sufficiency, and overall opportunity score."
        span="full"
        badge={{
          label:
            results.status === "completed"
              ? "Completed"
              : results.status === "failed"
              ? "Failed"
              : "In Progress",
          tone:
            results.status === "completed"
              ? "success"
              : results.status === "failed"
              ? "error"
              : "warn",
        }}
      >
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:col-span-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Product Category
              </p>
              <p className="mt-1 text-base font-semibold text-slate-900">
                {results.input.product_category}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Target City
              </p>
              <p className="mt-1 text-base font-semibold text-slate-900">
                {results.input.target_city}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Target Audience
              </p>
              <p className="mt-1 text-base font-semibold text-slate-900">
                {results.input.target_audience}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Data Sufficiency
              </p>
              <p className="mt-1 text-base font-semibold text-slate-900">
                {sufficiency
                  ? `${sufficiency.modules_with_data} / ${sufficiency.total_modules} modules with data`
                  : "Pending"}
              </p>
              <p className="mt-0.5 text-xs text-slate-500">
                Current step: {results.current_step ?? "unknown"}
              </p>
            </div>
          </div>

          <OpportunityScoreGauge
            score={scoring?.overall_score ?? null}
            tier={scoring?.tier ?? null}
            confidence={scoring?.confidence ?? 0}
          />
        </div>
      </SectionShell>

      {/* B. Demand Intelligence */}
      <SectionShell
        id="demand-intelligence"
        title="Demand Intelligence"
        subtitle="Google Trends findings, search interest patterns, and demand observations."
        badge={{
          label: metrics?.demand_metrics?.available ? "Data Available" : "Unavailable",
          tone: metrics?.demand_metrics?.available ? "success" : "neutral",
        }}
      >
        {metrics?.demand_metrics?.available ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Interest Index
                </p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.demand_metrics.interest_index ?? "N/A"}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Signals Collected
                </p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.demand_metrics.record_count}
                </p>
              </div>
            </div>
            {trendPoints.length >= 2 && <TrendLineChart points={trendPoints} />}
            {trendPoints.length === 1 && (
              <HorizontalBarChart
                data={trendPoints.map((p) => ({
                  label: p.label,
                  value: p.value,
                  max: 100,
                }))}
              />
            )}
            {trendPoints.length === 0 && demandItems.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Observed Search Demand Signals
                </p>
                <ul className="max-h-48 space-y-1.5 overflow-y-auto text-xs">
                  {demandItems.slice(0, 8).map((item, idx) => (
                    <li
                      key={idx}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-slate-700"
                    >
                      {String(item.term ?? item.date ?? JSON.stringify(item))}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <UnavailableBox
            reason={moduleFailureOrMissingReason(demandMod, "Google Trends")}
          />
        )}
      </SectionShell>

      {/* C. Competitor Intelligence */}
      <SectionShell
        id="competitor-intelligence"
        title="Competitor Intelligence"
        subtitle="Google Search competitor findings and Google Maps local competition."
        badge={{
          label: metrics?.competition_metrics?.available
            ? "Data Available"
            : "Unavailable",
          tone: metrics?.competition_metrics?.available ? "success" : "neutral",
        }}
      >
        {metrics?.competition_metrics?.available ? (
          <div className="space-y-4">
            <HorizontalBarChart data={competitorBars} />
            {metrics.competition_metrics.average_local_rating !== null && (
              <p className="text-xs text-slate-600">
                Average Google Maps Rating:{" "}
                <span className="font-semibold text-slate-900">
                  {metrics.competition_metrics.average_local_rating} / 5
                </span>
              </p>
            )}
            {(searchCompItems.length > 0 || localCompItems.length > 0) && (
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Observed Competitors
                </p>
                <ul className="max-h-56 space-y-1.5 overflow-y-auto text-xs">
                  {[...localCompItems, ...searchCompItems]
                    .slice(0, 10)
                    .map((item, idx) => (
                      <li
                        key={idx}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-slate-700"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-slate-900">
                            {String(
                              item.title ?? item.name ?? "Competitor"
                            )}
                          </span>
                          {item.rating !== undefined && item.rating !== null && (
                            <span className="shrink-0 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                              ★ {String(item.rating)}
                              {item.reviews ? ` (${String(item.reviews)})` : ""}
                            </span>
                          )}
                        </div>
                        {Boolean(item.address || item.displayed_link || item.snippet) && (
                          <p className="mt-0.5 line-clamp-1 text-[11px] text-slate-500">
                            {String(
                              item.address ?? item.displayed_link ?? item.snippet
                            )}
                          </p>
                        )}
                      </li>
                    ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <UnavailableBox
            reason={[
              moduleFailureOrMissingReason(searchCompMod, "Google Search"),
              moduleFailureOrMissingReason(localCompMod, "Google Maps"),
            ]
              .filter(Boolean)
              .join(" ")}
          />
        )}
      </SectionShell>

      {/* D. Product Intelligence */}
      <SectionShell
        id="product-intelligence"
        title="Product Intelligence"
        subtitle="Blinkit and Instamart product listings, pricing, and cross-platform comparison."
        badge={{
          label: metrics?.product_metrics?.available ? "Data Available" : "Unavailable",
          tone: metrics?.product_metrics?.available ? "success" : "neutral",
        }}
      >
        {metrics?.product_metrics?.available ? (
          <div className="space-y-4">
            <HorizontalBarChart data={productBars} unit=" SKUs" />
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
                <p className="text-xs font-semibold text-slate-700">
                  Blinkit Listings ({blinkitItems.length})
                </p>
                {blinkitItems.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-xs text-slate-600">
                    {blinkitItems.slice(0, 5).map((item, idx) => (
                      <li key={idx} className="flex justify-between gap-2">
                        <span className="truncate">
                          {String(item.name ?? item.title ?? item.sku ?? "Item")}
                        </span>
                        {item.price !== undefined && (
                          <span className="shrink-0 font-semibold text-slate-900">
                            ₹{String(item.price)}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1.5 text-xs text-slate-500">
                    {moduleFailureOrMissingReason(blinkitMod, "Blinkit Search")}
                  </p>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
                <p className="text-xs font-semibold text-slate-700">
                  Instamart Listings ({instamartItems.length})
                </p>
                {instamartItems.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-xs text-slate-600">
                    {instamartItems.slice(0, 5).map((item, idx) => (
                      <li key={idx} className="flex justify-between gap-2">
                        <span className="truncate">
                          {String(item.name ?? item.title ?? item.sku ?? "Item")}
                        </span>
                        {item.price !== undefined && (
                          <span className="shrink-0 font-semibold text-slate-900">
                            ₹{String(item.price)}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1.5 text-xs text-slate-500">
                    {moduleFailureOrMissingReason(instamartMod, "Instamart")}
                  </p>
                )}
              </div>
            </div>
          </div>
        ) : (
          <UnavailableBox
            reason={[
              moduleFailureOrMissingReason(blinkitMod, "Blinkit Search"),
              moduleFailureOrMissingReason(instamartMod, "Instamart"),
            ]
              .filter(Boolean)
              .join(" ")}
          />
        )}
      </SectionShell>

      {/* E. Customer Intelligence */}
      <SectionShell
        id="customer-intelligence"
        title="Customer Intelligence"
        subtitle="Customer reviews, categorized feedback, common complaints, and pain points."
        badge={{
          label: metrics?.customer_pain_metrics?.available
            ? "Data Available"
            : "Unavailable",
          tone: metrics?.customer_pain_metrics?.available ? "success" : "neutral",
        }}
      >
        {metrics?.customer_pain_metrics?.available ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Reviews Analyzed
                </p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.customer_pain_metrics.review_count ?? 0}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Negative Sentiment
                </p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {metrics.customer_pain_metrics.negative_sentiment_ratio !== null
                    ? `${Math.round(
                        metrics.customer_pain_metrics.negative_sentiment_ratio *
                          100
                      )}%`
                    : "N/A"}
                </p>
              </div>
            </div>
            {feedbackBars.length > 0 && <HorizontalBarChart data={feedbackBars} />}
            {painItems.length > 0 && (
              <ul className="max-h-56 space-y-1.5 overflow-y-auto text-xs">
                {painItems.slice(0, 8).map((item, idx) => (
                  <li
                    key={idx}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-slate-700"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-slate-800">
                        {String(item.place_title ?? item.user ?? "Customer Review")}
                      </span>
                      {item.rating !== undefined && item.rating !== null && (
                        <span className="shrink-0 rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                          ★ {String(item.rating)}
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-slate-600">
                      {String(
                        item.snippet ||
                          item.text ||
                          item.review ||
                          item.comment ||
                          "Rating-only review (no text provided)."
                      )}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <UnavailableBox
            reason={moduleFailureOrMissingReason(painMod, "Google Maps Reviews")}
          />
        )}
      </SectionShell>

      {/* F. Opportunity Engine */}
      <SectionShell
        id="opportunity-engine"
        title="Opportunity Engine"
        subtitle="Transparent multi-dimension scoring methodology and weighted opportunity breakdown."
        span="full"
        badge={{
          label: scoring?.status === "scored" ? "Scored" : "Insufficient Data",
          tone: scoring?.status === "scored" ? "success" : "warn",
        }}
      >
        {scoring ? (
          <div className="space-y-5">
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <OpportunityScoreGauge
                score={scoring.overall_score}
                tier={scoring.tier}
                confidence={scoring.confidence}
              />
              <div className="space-y-4 lg:col-span-2">
                <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                    Scoring Methodology
                  </p>
                  <p className="mt-1 text-sm text-slate-700">
                    {scoring.explanation}
                  </p>
                  <p className="mt-2 text-xs text-slate-500">
                    Configured weights: Demand (
                    {Math.round((scoring.weights_config.market_demand ?? 0.3) * 100)}
                    %), Competition (
                    {Math.round((scoring.weights_config.competition ?? 0.25) * 100)}
                    %), Product Availability (
                    {Math.round(
                      (scoring.weights_config.product_availability ?? 0.2) * 100
                    )}
                    %), Customer Pain Points (
                    {Math.round(
                      (scoring.weights_config.customer_pain_points ?? 0.25) * 100
                    )}
                    %). Minimum required dimensions:{" "}
                    {scoring.min_required_dimensions}.
                  </p>
                </div>

                {dimensionBars.length > 0 && (
                  <HorizontalBarChart data={dimensionBars} unit="/100" />
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {Object.entries(scoring.dimensions).map(([key, dim]) => (
                <div
                  key={key}
                  className="rounded-xl border border-slate-200 bg-slate-50/60 p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                      {key.replace(/_/g, " ")}
                    </p>
                    <span className="text-xs font-bold text-slate-900">
                      {dim.score === null ? "N/A" : `${dim.score}/100`}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-500">
                    {dim.rationale}
                  </p>
                  <p className="mt-2 text-[11px] text-slate-400">
                    Weight: {Math.round(dim.weight * 100)}%
                    {dim.weighted_contribution !== undefined
                      ? ` · Contribution: +${dim.weighted_contribution}`
                      : ""}
                  </p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <UnavailableBox reason="Opportunity scoring has not completed yet." />
        )}
      </SectionShell>

      {/* G. AI Research Report */}
      <SectionShell
        id="ai-research-report"
        title="AI Research Report"
        subtitle="Structured 8-section synthesis grounded strictly in collected research evidence."
        span="full"
        badge={{
          label: report?.llm_generated
            ? `AI Generated (${report.llm_model ?? "LLM"})`
            : report?.status === "llm_failed"
            ? "LLM Failed"
            : "Evidence Summary Only",
          tone: report?.llm_generated
            ? "success"
            : report?.status === "llm_failed"
            ? "error"
            : "warn",
        }}
      >
        {!report ? (
          <UnavailableBox reason="Report could not be retrieved for this investigation." />
        ) : (
          <div className="space-y-5">
            {report.error && (
              <div
                role="alert"
                className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
              >
                {report.message || report.error}
              </div>
            )}

            {!report.llm_generated && !report.error && report.message && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                {report.message}
              </div>
            )}

            {report.executive_summary && (
              <div className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-indigo-700">
                  Executive Summary
                </p>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-800">
                  {report.executive_summary}
                </p>
              </div>
            )}

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {Object.entries(report.sections ?? {}).map(([key, sec]) => (
                <article
                  key={key}
                  className="rounded-xl border border-slate-200 bg-slate-50/50 p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <h4 className="text-sm font-semibold text-slate-900">
                      {sec.title}
                    </h4>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                        sec.data_available
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-200 text-slate-600"
                      }`}
                    >
                      {sec.data_available ? "Evidence Backed" : "Data Unavailable"}
                    </span>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700 sm:text-sm">
                    {sec.summary}
                  </p>
                  {sec.key_points.length > 0 && (
                    <ul className="mt-2.5 list-disc space-y-1 pl-4 text-xs text-slate-600">
                      {sec.key_points.map((point, idx) => (
                        <li key={idx}>{point}</li>
                      ))}
                    </ul>
                  )}
                </article>
              ))}
            </div>
          </div>
        )}
      </SectionShell>
    </div>
  );
}
