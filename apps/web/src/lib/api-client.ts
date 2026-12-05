/**
 * API client for Astraeus backend services.
 *
 * All browser fetches route through the Next.js BFF proxy (/api/proxy/*),
 * never directly to FastAPI or under NextAuth's /api/auth/*.
 */

const API_BASE = '/api/proxy';

export interface ProblemDetails {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  code?: string;
  instance?: string;
  trace_id?: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    public body: unknown,
  ) {
    const problem =
      body && typeof body === 'object' ? (body as ProblemDetails) : null;
    const detail = problem?.detail || problem?.title || statusText;
    super(`API Error ${status}: ${detail}`);
    this.name = 'ApiError';
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  const url = `${API_BASE}${normalizedPath}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!res.ok) {
    const text = await res.text().catch(() => '');
    let body: unknown = null;
    if (text) {
      try {
        body = JSON.parse(text);
      } catch {
        body = text;
      }
    }
    throw new ApiError(res.status, res.statusText, body);
  }

  return res.json() as Promise<T>;
}

// --- Market Data / Data Health ---
export const dataHealth = {
  getRuns: (params?: { limit?: number }) =>
    request<DataHealthRun[]>(`/md/runs?limit=${params?.limit ?? 50}`),
  getGaps: () => request<DataGap[]>('/md/gaps'),
  getLineage: (symbol: string) =>
    request<LineageNode[]>(`/md/lineage?symbol=${encodeURIComponent(symbol)}`),
};

// --- Health / Readiness ---
export const health = {
  getReady: () => request<ReadinessResponse>('/readyz'),
};

// --- Types ---
export interface DataHealthRun {
  run_id: string;
  source: string;
  status: string;
  symbols_count: number;
  rows_fetched: number;
  rows_written: number;
  rows_skipped: number;
  started_at: string;
  completed_at: string | null;
}

export interface DataGap {
  symbol: string;
  resolution: string;
  expected_ts: string;
  detected_at: string;
  resolved_at: string | null;
}

export interface LineageNode {
  target_table: string;
  target_pk: Record<string, string>;
  source: string;
  source_endpoint: string | null;
  source_response_hash: string;
  source_response_uri: string | null;
  schema_version: number;
  ingest_run_id: string;
  written_at: string;
}

export interface ReadinessCheck {
  name: string;
  healthy: boolean;
  detail: string | null;
}

export interface ReadinessResponse {
  status: string;
  service: string;
  checks: ReadinessCheck[];
}
