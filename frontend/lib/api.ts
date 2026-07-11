export type Asset = { id: string; user_id: string; asset_type: string; brand: string; model: string; serial_number: string | null; purchase_date: string | null; warranty_end_date: string | null; purchase_price: string | null; currency: string; location_name: string | null; notes: string | null; created_at: string; updated_at: string };
export type AssetInput = Pick<Asset, "asset_type" | "brand" | "model"> & Partial<Pick<Asset, "serial_number" | "purchase_date" | "warranty_end_date" | "purchase_price" | "currency" | "location_name" | "notes">>;
export type Memory = { id: string; user_id: string; asset_id: string; incident_id: string | null; memory_type: string; title: string; content: string; source_type: string; source_id: string | null; metadata: Record<string, unknown>; importance_score: number; confidence: number; occurred_at: string; created_at: string };
export type MemoryResult = { memory: Memory; similarity: number };
export type GuardianResult = { asset_id: string; question: string; summary: string; warranty: { status: "active" | "expired" | "unknown"; end_date: string | null; evidence: string[] }; recurrence: { detected: boolean; count: number; related_incident_ids: string[]; related_memory_ids: string[]; explanation: string }; possible_causes: { cause: string; confidence: number; evidence_memory_ids: string[] }[]; safe_checks: string[]; requires_professional_service: boolean; safety_warning: string | null; recommended_next_action: string; confidence: number; evidence: { memory_id: string; memory_type: string; title: string; occurred_at: string; similarity: number; source_type: string }[]; provider: "local" | "bedrock"; development_fallback: boolean; observation_memory_id: string | null; external_action_requires_approval: boolean };

type ApiErrorKind = "network" | "timeout" | "http" | "contract" | "configuration";

export class ApiError extends Error {
  constructor(public status: number, public detail: string, public kind: ApiErrorKind) { super(detail); }
  get isTransportFailure() { return this.kind === "network" || this.kind === "timeout"; }
}

function normalizeBaseUrl(raw: string): string {
  try {
    const url = new URL(raw.trim());
    url.pathname = url.pathname.replace(/\/+$/, "");
    if (url.pathname.endsWith("/api/v1")) url.pathname = url.pathname.slice(0, -7);
    if (url.pathname && url.pathname !== "/") throw new Error("unexpected base path");
    return url.toString().replace(/\/+$/, "");
  } catch {
    throw new ApiError(0, "NEXT_PUBLIC_API_BASE_URL must be an absolute API origin such as http://localhost:8000.", "configuration");
  }
}

export const apiBaseUrl = normalizeBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000");

export function buildApiUrl(path: string): string {
  const normalizedPath = `/${path}`.replace(/\/{2,}/g, "/");
  return `${apiBaseUrl}${normalizedPath}`;
}

function statusMessage(status: number): string {
  if (status === 404) return "The requested API endpoint was not found.";
  if (status === 401 || status === 403) return "You do not have access to this resource.";
  if (status >= 500) return "The FixRecall API encountered an error.";
  if (status === 422) return "The FixRecall API rejected the request data.";
  return `The FixRecall API request failed (${status}).`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10_000);
  try {
    const response = await fetch(buildApiUrl(path), { ...init, headers: { "Content-Type": "application/json", ...init?.headers }, signal: controller.signal, cache: "no-store" });
    if (!response.ok) throw new ApiError(response.status, statusMessage(response.status), "http");
    try { return await response.json() as T; }
    catch { throw new ApiError(response.status, "The FixRecall API returned malformed JSON.", "contract"); }
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") throw new ApiError(0, "The FixRecall API request timed out.", "timeout");
    throw new ApiError(0, "Unable to reach the FixRecall API.", "network");
  } finally { clearTimeout(timer); }
}

function isAsset(value: unknown): value is Asset {
  if (!value || typeof value !== "object") return false;
  const item = value as Partial<Asset>;
  return typeof item.id === "string" && typeof item.asset_type === "string" && typeof item.brand === "string" && typeof item.model === "string";
}

async function listAssets(): Promise<Asset[]> {
  const value = await request<unknown>("/api/v1/assets");
  if (!Array.isArray(value) || !value.every(isAsset)) throw new ApiError(200, "The asset API returned an unexpected response.", "contract");
  return value;
}

export const api = {
  health: () => request<{ status: string }>("/health"),
  listAssets,
  getAsset: (id: string) => request<Asset>(`/api/v1/assets/${id}`),
  getTimeline: (id: string) => request<Memory[]>(`/api/v1/assets/${id}/timeline`),
  getMemories: (id: string) => request<Memory[]>(`/api/v1/assets/${id}/memory`),
  createAsset: (data: AssetInput) => request<Asset>("/api/v1/assets", { method: "POST", body: JSON.stringify(data) }),
  searchMemory: (data: { query: string; asset_id?: string; memory_types?: string[]; limit: number }) => request<MemoryResult[]>("/api/v1/memory/search", { method: "POST", body: JSON.stringify(data) }),
  analyze: (id: string, data: { question: string; save_observation: boolean; max_memories: number }) => request<GuardianResult>(`/api/v1/assets/${id}/guardian/analyze`, { method: "POST", body: JSON.stringify(data) }),
};

export const demoMode = process.env.NEXT_PUBLIC_DEMO_MODE === "true";
export const demoAssets: Asset[] = [{ id: "00000000-0000-4000-8000-000000000010", user_id: "demo", asset_type: "Laptop", brand: "Framework", model: "Laptop 13", serial_number: "DEMO-001", purchase_date: "2025-03-12", warranty_end_date: "2027-03-12", purchase_price: "1499.00", currency: "USD", location_name: "Home office", notes: "Curated demo fallback record.", created_at: "2025-03-12T10:00:00Z", updated_at: "2026-06-18T09:00:00Z" }];

export async function loadAssets(): Promise<{ assets: Asset[]; fallback: boolean }> {
  try { return { assets: await api.listAssets(), fallback: false }; }
  catch (error) {
    if (demoMode && error instanceof ApiError && error.isTransportFailure) return { assets: demoAssets, fallback: true };
    throw error;
  }
}
