export const AUTH_TOKEN_KEY = "aos_access_token";
export const AUTH_USER_KEY = "aos_auth_user";
const TOKEN_KEY = AUTH_TOKEN_KEY;
const USER_KEY = AUTH_USER_KEY;

export type AuthUser = {
  id: string;
  email: string;
  name?: string | null;
};

let sessionGeneration = 0;

export function getSessionGeneration(): number {
  return sessionGeneration;
}

function bumpSessionGeneration() {
  sessionGeneration += 1;
}

export function getStoredAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function getStoredAuthUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function setAuthSession(accessToken: string, user: AuthUser) {
  localStorage.setItem(TOKEN_KEY, accessToken);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  bumpSessionGeneration();
  window.dispatchEvent(new Event("aos-auth-changed"));
}

export function updateStoredAuthUser(user: AuthUser) {
  try {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  } catch {
    // ignore
  }
}

export function clearAuthSession() {
  try {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  } catch {
    // ignore
  }
  bumpSessionGeneration();
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("aos-auth-changed"));
  }
}

export function isBearerAuthMode(): boolean {
  const mode = (process.env.NEXT_PUBLIC_API_AUTH_MODE || "").trim().toLowerCase();
  return mode === "bearer";
}
