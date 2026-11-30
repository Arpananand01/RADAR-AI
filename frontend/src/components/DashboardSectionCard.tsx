import type { DashboardSectionMeta } from "@/components/Sidebar";

interface DashboardSectionCardProps {
  section: DashboardSectionMeta;
  submittedScope: {
    product_category: string;
    target_city: string;
    target_audience: string;
  } | null;
}

export function DashboardSectionCard({
  section,
  submittedScope,
}: DashboardSectionCardProps) {
  return (
    <section
      id={section.id}
      aria-labelledby={`${section.id}-title`}
      className={`scroll-mt-20 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6 ${
        section.span === "full" ? "lg:col-span-2" : ""
      }`}
    >
      <div className="flex flex-col gap-2 border-b border-slate-100 pb-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h3
            id={`${section.id}-title`}
            className="text-base font-semibold text-slate-900"
          >
            {section.title}
          </h3>
          <p className="mt-0.5 text-sm text-slate-500">{section.description}</p>
        </div>
        <span className="inline-flex w-fit items-center rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
          Not Conducted
        </span>
      </div>

      <div className="mt-5 rounded-xl border border-dashed border-slate-200 bg-slate-50/70 p-5">
        <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-medium text-slate-800">
              Research has not been conducted yet
            </p>
            <p className="mt-1 text-xs leading-relaxed text-slate-500">
              {submittedScope
                ? `Scope received for ${submittedScope.product_category} in ${submittedScope.target_city} (${submittedScope.target_audience}). Analysis modules will populate this section once Phase 2+ pipelines are active.`
                : "Submit a product category, target city, and target audience above to prepare an analysis."}
            </p>
          </div>
        </div>

        <div
          className={`mt-4 grid grid-cols-1 gap-3 ${
            section.slots.length === 3 ? "sm:grid-cols-3" : "sm:grid-cols-2"
          }`}
        >
          {section.slots.map((slot) => (
            <div
              key={slot}
              className="rounded-lg border border-slate-200/80 bg-white px-3.5 py-3"
            >
              <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                {slot}
              </p>
              <p className="mt-1.5 text-xs text-slate-400">
                Awaiting research data
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
