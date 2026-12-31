import {
  clearAuthSession,
  getSessionGeneration,
  getStoredAccessToken,
  updateStoredAuthUser,
  type AuthUser,
} from "./auth";

export const SESSION_RECOVERY_MESSAGE = "Your session expired. Sign in again.";
export const SESSION_UNAVAILABLE_MESSAGE =
  "Can't reach StudyFlows right now. Check your connection and try again.";

const STUDYFLOWS_SESSION_DETAILS = new Set([
  "Missing bearer token",
  "Invalid bearer token",
  "Unknown user",
]);

const RAW_BEARER_DETAILS = new Set([
  "Missing bearer token",
  "Invalid bearer token",
  "Unknown user",
]);

let sessionInvalidated = false;

export function consumeSessionInvalidated(): boolean {
  const invalidated = sessionInvalidated;
  sessionInvalidated = false;
  return invalidated;
}

export function markSessionInvalidated() {
  sessionInvalidated = true;
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("aos-auth-changed"));
  }
}

export type SessionCheckResult =
  | { status: "authenticated"; user: AuthUser }
  | { status: "missing" }
  | { status: "invalid" }
  | { status: "unavailable"; message: string };

export type SessionRequestContext = {
  token: string | null;
  generation: number;
};

export function captureSessionRequestContext(): SessionRequestContext {
  return {
    token: getStoredAccessToken(),
    generation: getSessionGeneration(),
  };
}

export function isStudyFlowsSessionFailure(status: number, detail: string | null | undefined): boolean {
  if (status !== 401) return false;
  if (!detail) return false;
  return STUDYFLOWS_SESSION_DETAILS.has(detail.trim());
}

export function mapAuthErrorMessage(message: string): string {
  const trimmed = message.trim();
  if (RAW_BEARER_DETAILS.has(trimmed)) return SESSION_RECOVERY_MESSAGE;
  return message;
}

export function handleUnauthorizedResponse(
  status: number,
  detail: string | null | undefined,
  request: SessionRequestContext,
): boolean {
  if (!isStudyFlowsSessionFailure(status, detail)) return false;
  if (request.generation !== getSessionGeneration()) return false;
  const current = getStoredAccessToken();
  // Only the session that actually sent the failed request may be cleared.
  // A tokenless request must not wipe a login that completed afterwards,
  // including a login in another tab where generation is independent.
  if (request.token !== current) {
    // Another tab already removed this session. Keep the recovery notice,
    // but do not clear a newer token that replaced it.
    if (request.token && !current) markSessionInvalidated();
    return false;
  }
  if (!current) return false;
  sessionInvalidated = true;
  clearAuthSession();
  return true;
}

function apiBase(): string {
  const configured = (process.env.NEXT_PUBLIC_API_BASE_URL || "").trim();
  if (configured.startsWith("http://") || configured.startsWith("https://")) return configured;
  if (typeof window !== "undefined") {
    const path = configured || "/backend";
    return `${window.location.origin}${path.startsWith("/") ? path : `/${path}`}`;
  }
  return configured || "http://localhost:8000";
}

async function readDetail(res: Response): Promise<string | null> {
  try {
    const body = (await res.json()) as { detail?: string };
    if (typeof body?.detail === "string" && body.detail.trim()) return body.detail.trim();
  } catch {
    // ignore non-JSON bodies
  }
  return null;
}

export async function checkStoredSession(
  fetchImpl: typeof fetch = fetch,
): Promise<SessionCheckResult> {
  const token = getStoredAccessToken();
  if (!token) return { status: "missing" };
  const request = captureSessionRequestContext();

  let res: Response;
  try {
    res = await fetchImpl(`${apiBase()}/auth/me`, {
      cache: "no-store",
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch {
    return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
  }

  if (res.ok) {
    try {
      const user = (await res.json()) as AuthUser;
      if (!user?.id || !user?.email) {
        return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
      }
      if (getStoredAccessToken() !== token) {
        return checkStoredSession(fetchImpl);
      }
      updateStoredAuthUser(user);
      return { status: "authenticated", user };
    } catch {
      return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
    }
  }

  if (res.status === 401) {
    const detail = await readDetail(res);
    handleUnauthorizedResponse(401, detail || "Invalid bearer token", request);
    if (getStoredAccessToken() && getStoredAccessToken() !== token) {
      // Stale 401 after a newer login: keep the current session and re-check.
      return checkStoredSession(fetchImpl);
    }
    if (getStoredAccessToken() === token) {
      return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
    }
    return { status: "invalid" };
  }

  return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
}
