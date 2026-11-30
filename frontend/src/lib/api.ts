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
  status: string;
  message: string;
  input: ResearchInput;
}

export interface ResearchHistoryItem {
  id: string;
  product_category: string;
  target_city: string;
  target_audience: string;
  created_at: string;
}

export interface ResearchHistoryResponse {
  items: ResearchHistoryItem[];
  message: string;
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
    const errorText = await response.text().catch(() => "");
    throw new Error(
      errorText || `Request failed with status ${response.status}`
    );
  }

  return (await response.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health");
}

export function startResearch(
  payload: ResearchInput
): Promise<StartResearchResponse> {
  return apiRequest<StartResearchResponse>("/api/research/start", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchResearchHistory(): Promise<ResearchHistoryResponse> {
  return apiRequest<ResearchHistoryResponse>("/api/research/history");
}
