/**
 * Consistent API communication layer for the FastAPI backend.
 */

const DEFAULT_API_BASE_URL = "http://localhost:8000";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") ||
  DEFAULT_API_BASE_URL;

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
  database: {
    status: "connected" | "disconnected" | string;
    database?: string;
    detail?: string;
  };
}

export interface ResearchInput {
  product_category: string;
  target_city: string;
  target_audience: string;
}

export interface StartResearchResponse {
  research_id: string;
  status: "pending" | "processing" | "completed" | "failed" | string;
  input: ResearchInput;
  created_at: string;
  message: string;
}

export interface ResearchErrorEntry {
  module: string;
  error: string;
}

export interface ResearchStatusResponse {
  research_id: string;
  status: "pending" | "processing" | "completed" | "failed" | string;
  current_step: string | null;
  modules_status: Record<string, string>;
  input: ResearchInput;
  opportunity_ids: string[];
  report_id: string | null;
  errors: ResearchErrorEntry[];
  created_at: string;
  updated_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface NormalizedModuleEntry {
  source: string;
  priority: string;
  status: string;
  data_available: boolean;
  record_count: number;
  normalized_data: {
    module: string;
    source: string;
    data_present: boolean;
    record_count: number;
    payload: Record<string, unknown>;
  } | null;
  validation_warnings: string[];
  error: string | null;
}

export interface DimensionScore {
  weight: number;
  status: "scored" | "insufficient_data" | string;
  score: number | null;
  rationale: string;
  effective_weight?: number;
  weighted_contribution?: number;
}

export interface OpportunityScoring {
  status: "scored" | "insufficient_data" | string;
  overall_score: number | null;
  tier: "high" | "moderate" | "low" | null;
  confidence: number;
  available_dimensions: number;
  min_required_dimensions: number;
  weights_config: Record<string, number>;
  dimensions: Record<string, DimensionScore>;
  explanation: string;
}

export interface MarketMetrics {
  data_sufficiency: {
    total_modules: number;
    modules_with_data: number;
    coverage_ratio: number;
    not_configured_modules: string[];
    failed_modules: string[];
    priority_coverage: Record<string, { total: number; with_data: number }>;
    sufficient_for_full_analysis: boolean;
  };
  demand_metrics: {
    available: boolean;
    interest_index: number | null;
    record_count: number;
  };
  competition_metrics: {
    available: boolean;
    online_competitor_count: number | null;
    local_competitor_count: number | null;
    average_local_rating: number | null;
  };
  product_metrics: {
    available: boolean;
    primary_platform_product_count: number | null;
    cross_platform_product_count: number | null;
  };
  customer_pain_metrics: {
    available: boolean;
    review_count: number | null;
    negative_sentiment_ratio: number | null;
  };
}

export interface ResearchJobResults {
  research_id: string;
  input: ResearchInput;
  status: "pending" | "processing" | "completed" | "failed" | string;
  current_step: string | null;
  modules_status: Record<string, string>;
  raw_data: Record<string, {
    source?: string;
    priority?: string;
    status?: string;
    message?: string;
    error?: string | null;
    fetched_at?: string;
    payload?: unknown;
  }>;
  normalized_data: {
    total_modules: number;
    available_modules: string[];
    unconfigured_modules: string[];
    failed_modules: string[];
    validation_warnings: string[];
    modules: Record<string, NormalizedModuleEntry>;
  };
  metrics: MarketMetrics;
  opportunity_scoring: OpportunityScoring | null;
  opportunity_ids: string[];
  report_id: string | null;
  errors: ResearchErrorEntry[];
  created_at: string;
  updated_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface ReportSection {
  title: string;
  summary: string;
  key_points: string[];
  data_available: boolean;
  unavailable_reason: string | null;
}

export interface ReportResponse {
  report_id: string | null;
  research_id: string;
  status: string;
  llm_generated: boolean;
  llm_provider?: string;
  llm_model?: string;
  input: ResearchInput;
  executive_summary: string | null;
  sections: Record<string, ReportSection>;
  data_sufficiency?: MarketMetrics["data_sufficiency"];
  opportunity_scoring_status?: string | null;
  opportunity_ids?: string[];
  error?: string | null;
  message?: string;
  created_at?: string;
  updated_at?: string;
}

export interface ResearchHistoryItem {
  research_id: string;
  product_category: string;
  target_city: string;
  target_audience: string;
  status: string;
  current_step: string | null;
  opportunity_count: number;
  report_id: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface ResearchHistoryResponse {
  items: ResearchHistoryItem[];
  count: number;
  limit: number;
  skip: number;
}

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let detailMessage = `Request failed with status ${response.status}`;
    try {
      const parsed = (await response.json()) as { detail?: string; error?: string };
      if (parsed.detail) {
        detailMessage = parsed.error
          ? `${parsed.detail} (${parsed.error})`
          : parsed.detail;
      }
    } catch {
      const text = await response.text().catch(() => "");
      if (text) detailMessage = text;
    }
    throw new Error(detailMessage);
  }

  return (await response.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health");
}

export function startResearch(
  payload: ResearchInput
): Promise<StartResearchResponse> {
  return apiRequest<StartResearchResponse>("/api/v1/research", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchResearchStatus(
  researchId: string
): Promise<ResearchStatusResponse> {
  return apiRequest<ResearchStatusResponse>(
    `/api/v1/research/${encodeURIComponent(researchId)}`
  );
}

export function fetchResearchResults(
  researchId: string
): Promise<ResearchJobResults> {
  return apiRequest<ResearchJobResults>(
    `/api/v1/research/${encodeURIComponent(researchId)}/results`
  );
}

export function fetchReport(
  reportOrResearchId: string
): Promise<ReportResponse> {
  return apiRequest<ReportResponse>(
    `/api/v1/reports/${encodeURIComponent(reportOrResearchId)}`
  );
}

export function fetchResearchHistory(
  limit = 20,
  skip = 0
): Promise<ResearchHistoryResponse> {
  return apiRequest<ResearchHistoryResponse>(
    `/api/v1/history?limit=${limit}&skip=${skip}`
  );
}
