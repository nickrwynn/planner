export const AUTH_TOKEN_KEY = "aos_access_token";
export const AUTH_USER_KEY = "aos_auth_user";
export const AUTH_SESSION_MARKER_KEY = "aos_session_present";

export type AuthUser = {
  id: string;
  email: string;
  name?: string | null;
};

let sessionGeneration = 0;
let memoryAccessToken: string | null = null;
let memoryAuthUser: AuthUser | null = null;

export function getSessionGeneration(): number {
  return sessionGeneration;
}

function bumpSessionGeneration() {
  sessionGeneration += 1;
}

function readMarker(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return localStorage.getItem(AUTH_SESSION_MARKER_KEY) === "1";
  } catch {
    return false;
  }
}

function writeMarker(present: boolean) {
  if (typeof window === "undefined") return;
  try {
    if (present) localStorage.setItem(AUTH_SESSION_MARKER_KEY, "1");
    else localStorage.removeItem(AUTH_SESSION_MARKER_KEY);
    localStorage.removeItem(AUTH_TOKEN_KEY);
    if (!present) localStorage.removeItem(AUTH_USER_KEY);
  } catch {
    // ignore
  }
}

export function getStoredAccessToken(): string | null {
  return memoryAccessToken;
}

export function getStoredAuthUser(): AuthUser | null {
  if (memoryAuthUser) return memoryAuthUser;
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(AUTH_USER_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function hasRefreshSessionMarker(): boolean {
  return Boolean(memoryAccessToken) || readMarker();
}

export function setAuthSession(accessToken: string, user: AuthUser, options?: { notify?: boolean }) {
  memoryAccessToken = accessToken;
  memoryAuthUser = user;
  writeMarker(true);
  try {
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));
  } catch {
    // ignore
  }
  bumpSessionGeneration();
  if (options?.notify !== false && typeof window !== "undefined") {
    window.dispatchEvent(new Event("aos-auth-changed"));
  }
}

export function dropLocalSession() {
  memoryAccessToken = null;
  memoryAuthUser = null;
  writeMarker(false);
  bumpSessionGeneration();
}

export function updateStoredAuthUser(user: AuthUser) {
  memoryAuthUser = user;
  try {
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));
  } catch {
    // ignore
  }
}

export function clearAuthSession() {
  memoryAccessToken = null;
  memoryAuthUser = null;
  writeMarker(false);
  bumpSessionGeneration();
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("aos-auth-changed"));
  }
}

export function isBearerAuthMode(): boolean {
  const mode = (process.env.NEXT_PUBLIC_API_AUTH_MODE || "").trim().toLowerCase();
  return mode === "bearer";
}
