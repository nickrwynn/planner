import {
  clearAuthSession,
  dropLocalSession,
  getSessionGeneration,
  getStoredAccessToken,
  getStoredAuthUser,
  hasRefreshSessionMarker,
  setAuthSession,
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
let refreshInFlight: Promise<SessionCheckResult> | null = null;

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
  if (request.generation !== getSessionGeneration()) {
    if (request.token && !getStoredAccessToken()) markSessionInvalidated();
    return false;
  }
  const current = getStoredAccessToken();
  if (request.token !== current) {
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

export async function refreshStoredSession(
  fetchImpl: typeof fetch = fetch,
): Promise<SessionCheckResult> {
  if (refreshInFlight) return refreshInFlight;
  refreshInFlight = (async () => {
    const request = captureSessionRequestContext();
    let res: Response;
    try {
      res = await fetchImpl(`${apiBase()}/auth/refresh`, {
        method: "POST",
        credentials: "include",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
    } catch {
      return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
    }
    if (res.ok) {
      try {
        const body = (await res.json()) as { access_token?: string; user?: AuthUser };
        if (!body?.access_token || !body.user?.id || !body.user?.email) {
          return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
        }
        if (request.generation !== getSessionGeneration()) {
          if (!getStoredAccessToken() && !hasRefreshSessionMarker()) {
            await logoutSession(fetchImpl, { localAlreadyCleared: true });
            return { status: "missing" };
          }
          const currentUser = getStoredAuthUser();
          if (currentUser?.id === body.user.id && getStoredAccessToken()) {
            return { status: "authenticated", user: currentUser };
          }
        }
        const sameUserRefresh = getStoredAuthUser()?.id === body.user.id;
        setAuthSession(body.access_token, body.user, { notify: !sameUserRefresh });
        return { status: "authenticated", user: body.user };
      } catch {
        return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
      }
    }
    if (res.status === 429 || res.status >= 500) {
      return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
    }
    if (res.status === 401) {
      if (request.generation !== getSessionGeneration() || getStoredAccessToken() !== request.token) {
        if (getStoredAccessToken()) {
          return checkStoredSession(fetchImpl);
        }
        return { status: "missing" };
      }
      if (hasRefreshSessionMarker() || getStoredAccessToken()) {
        sessionInvalidated = true;
        clearAuthSession();
        return { status: "invalid" };
      }
      return { status: "missing" };
    }
    return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
  })();
  try {
    return await refreshInFlight;
  } finally {
    refreshInFlight = null;
  }
}

export async function checkStoredSession(
  fetchImpl: typeof fetch = fetch,
): Promise<SessionCheckResult> {
  let token = getStoredAccessToken();
  if (!token) {
    if (!hasRefreshSessionMarker()) return { status: "missing" };
    return refreshStoredSession(fetchImpl);
  }
  const request = captureSessionRequestContext();

  let res: Response;
  try {
    res = await fetchImpl(`${apiBase()}/auth/me`, {
      cache: "no-store",
      credentials: "include",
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
    if (getStoredAccessToken() && getStoredAccessToken() !== token) {
      return checkStoredSession(fetchImpl);
    }
    if (isStudyFlowsSessionFailure(401, detail || "Invalid bearer token")) {
      const refreshed = await refreshStoredSession(fetchImpl);
      if (refreshed.status === "authenticated") return refreshed;
      if (refreshed.status === "unavailable") return refreshed;
    }
    handleUnauthorizedResponse(401, detail || "Invalid bearer token", request);
    if (getStoredAccessToken() && getStoredAccessToken() !== token) {
      return checkStoredSession(fetchImpl);
    }
    if (getStoredAccessToken() === token) {
      return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
    }
    return { status: "invalid" };
  }

  return { status: "unavailable", message: SESSION_UNAVAILABLE_MESSAGE };
}

export async function logoutSession(
  fetchImpl: typeof fetch = fetch,
  options?: { localAlreadyCleared?: boolean },
): Promise<void> {
  if (!options?.localAlreadyCleared) clearAuthSession();
  try {
    await fetchImpl(`${apiBase()}/auth/logout`, {
      method: "POST",
      credentials: "include",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
  } catch {
    // Local sign-out still proceeds if the network call fails.
  }
}

export function syncSessionFromStorage(): void {
  if (!hasRefreshSessionMarker() && getStoredAccessToken()) {
    dropLocalSession();
  }
}
