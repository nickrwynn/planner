import {
  captureSessionRequestContext,
  handleUnauthorizedResponse,
  mapAuthErrorMessage,
} from "./session";

const isServer = typeof window === "undefined";
const API_BASE =
  (isServer ? process.env.API_INTERNAL_BASE_URL : undefined) ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://localhost:8000";

function getApiAuthMode(): "dev" | "bearer" {
  const mode = (
    isServer ? process.env.API_AUTH_MODE : process.env.NEXT_PUBLIC_API_AUTH_MODE
  )?.trim().toLowerCase();
  if (mode === "bearer") return "bearer";
  return "dev";
}

function getBrowserAccessToken(): string | null {
  if (isServer) return null;
  try {
    return localStorage.getItem("aos_access_token");
  } catch {
    return null;
  }
}

/**
 * Production auth: send JWT bearer token (runtime localStorage preferred).
 * Dev fallback: `X-User-Id` can still be used when API runs in AUTH_MODE=dev.
 */
export function getApiHeaders(): Record<string, string> {
  const headers: Record<string, string> = {};
  const authMode = getApiAuthMode();
  if (isServer) {
    const token = process.env.API_BEARER_TOKEN?.trim() || process.env.DEV_BEARER_TOKEN?.trim();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const id = process.env.DEV_USER_ID?.trim() || process.env.API_USER_ID?.trim();
    if (authMode === "dev" && id && !token) headers["X-User-Id"] = id;
  } else {
    const sessionToken = getBrowserAccessToken();
    const envToken =
      process.env.NEXT_PUBLIC_API_BEARER_TOKEN?.trim() || process.env.NEXT_PUBLIC_DEV_BEARER_TOKEN?.trim();
    const token = sessionToken || envToken;
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const id =
      process.env.NEXT_PUBLIC_DEV_USER_ID?.trim() || process.env.NEXT_PUBLIC_API_USER_ID?.trim();
    if (authMode === "dev" && id && !token) headers["X-User-Id"] = id;
  }
  return headers;
}

async function readErrorDetail(res: Response): Promise<string> {
  let detail = `${res.status} ${res.statusText}`;
  try {
    const body = (await res.json()) as { detail?: string | { msg?: string }[] };
    if (typeof body?.detail === "string" && body.detail.trim()) {
      detail = body.detail;
    } else if (Array.isArray(body?.detail) && body.detail.length > 0) {
      const first = body.detail[0];
      if (first && typeof first.msg === "string" && first.msg.trim()) {
        detail = first.msg;
      }
    }
  } catch {
    // keep fallback
  }
  return detail;
}

async function apiError(res: Response, request = captureSessionRequestContext()): Promise<Error> {
  const detail = await readErrorDetail(res);
  if (!isServer) {
    handleUnauthorizedResponse(res.status, detail, request);
  }
  return new Error(mapAuthErrorMessage(detail));
}

export function toErrorMessage(e: unknown): string {
  if (e instanceof Error && e.message.trim()) return mapAuthErrorMessage(e.message);
  if (typeof e === "string" && e.trim()) return mapAuthErrorMessage(e);
  return "Request failed";
}

async function apiFetch(path: string, init: RequestInit): Promise<Response> {
  const request = captureSessionRequestContext();
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) throw await apiError(res, request);
  return res;
}

export async function apiGet<T>(path: string): Promise<T> {
  const res = await apiFetch(path, { cache: "no-store", headers: getApiHeaders() });
  return (await res.json()) as T;
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const res = await apiFetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...getApiHeaders() },
    body: JSON.stringify(body)
  });
  return (await res.json()) as T;
}

export async function apiPut<T>(path: string, body: unknown): Promise<T> {
  const res = await apiFetch(path, {
    method: "PUT",
    headers: { "Content-Type": "application/json", ...getApiHeaders() },
    body: JSON.stringify(body)
  });
  return (await res.json()) as T;
}

export async function apiPatch<T>(path: string, body: unknown): Promise<T> {
  const res = await apiFetch(path, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", ...getApiHeaders() },
    body: JSON.stringify(body)
  });
  return (await res.json()) as T;
}

export async function apiDelete<T>(path: string): Promise<T> {
  const res = await apiFetch(path, { method: "DELETE", headers: getApiHeaders() });
  return (await res.json()) as T;
}

/** Fetch a binary resource (e.g. PDF) with auth headers and return an object URL. Caller should revoke. */
export async function apiGetBlobUrl(path: string): Promise<string> {
  const res = await apiFetch(path, { cache: "no-store", headers: getApiHeaders() });
  const blob = await res.blob();
  return URL.createObjectURL(blob);
}

/** Fetch a binary resource as ArrayBuffer (preferred for pdf.js — blob URLs fail in the worker). */
export async function apiGetArrayBuffer(path: string): Promise<ArrayBuffer> {
  const res = await apiFetch(path, { cache: "no-store", headers: getApiHeaders() });
  return res.arrayBuffer();
}

/** Multipart upload: do not set Content-Type (browser sets boundary). Only attaches auth headers. */
export async function apiPostForm<T>(path: string, form: FormData): Promise<T> {
  const res = await apiFetch(path, {
    method: "POST",
    headers: getApiHeaders(),
    body: form
  });
  return (await res.json()) as T;
}
