import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { register } from "node:module";

register("data:text/javascript,export async function resolve(specifier, context, next) { if (specifier.startsWith(\".\") && !specifier.endsWith(\".ts\") && !specifier.endsWith(\".js\") && !specifier.endsWith(\".mjs\")) { try { return await next(specifier + \".ts\", context); } catch {} } return next(specifier, context); }");

const store = new Map();
const listeners = new Map();

globalThis.localStorage = {
  getItem(key) {
    return store.has(key) ? store.get(key) : null;
  },
  setItem(key, value) {
    store.set(key, String(value));
  },
  removeItem(key) {
    store.delete(key);
  },
};

globalThis.window = {
  location: { origin: "http://localhost:3000" },
  dispatchEvent(event) {
    const list = listeners.get(event.type) || [];
    for (const fn of list) fn(event);
    return true;
  },
  addEventListener(type, fn) {
    const list = listeners.get(type) || [];
    list.push(fn);
    listeners.set(type, list);
  },
  removeEventListener() {},
};

process.env.NEXT_PUBLIC_API_BASE_URL = "/backend";
process.env.NEXT_PUBLIC_API_AUTH_MODE = "bearer";

const auth = await import(pathToFileURL(new URL("../lib/auth.ts", import.meta.url).pathname).href);
const session = await import(pathToFileURL(new URL("../lib/session.ts", import.meta.url).pathname).href);
const api = await import(pathToFileURL(new URL("../lib/api.ts", import.meta.url).pathname).href);

function resetSession() {
  store.clear();
  auth.clearAuthSession();
}

function jsonResponse(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

let passed = 0;
async function test(name, fn) {
  resetSession();
  await fn();
  passed += 1;
  console.log(`ok ${passed} ${name}`);
}

await test("T-AUTH-01-001 valid /auth/me authenticates and stores user", async () => {
  auth.setAuthSession("good-token", { id: "u1", email: "old@test.dev" });
  const result = await session.checkStoredSession(async (url, init) => {
    assert.equal(String(url), "http://localhost:3000/backend/auth/me");
    assert.equal(init.headers.Authorization, "Bearer good-token");
    return jsonResponse(200, { id: "u1", email: "new@test.dev", name: "New" });
  });
  assert.equal(result.status, "authenticated");
  assert.equal(auth.getStoredAuthUser().email, "new@test.dev");
  assert.equal(auth.getStoredAccessToken(), "good-token");
});

await test("T-AUTH-01-002 expired token clears session", async () => {
  auth.setAuthSession("expired-token", { id: "u1", email: "a@test.dev" });
  const result = await session.checkStoredSession(async (url) => {
    if (String(url).endsWith("/auth/refresh")) {
      return jsonResponse(401, { detail: "Invalid refresh token" });
    }
    return jsonResponse(401, { detail: "Invalid bearer token" });
  });
  assert.equal(result.status, "invalid");
  assert.equal(auth.getStoredAccessToken(), null);
  assert.equal(session.consumeSessionInvalidated(), true);
});

await test("T-AUTH-01-003 invalid token clears session", async () => {
  auth.setAuthSession("bad-token", { id: "u1", email: "a@test.dev" });
  const result = await session.checkStoredSession(async () =>
    jsonResponse(401, { detail: "Invalid bearer token" }),
  );
  assert.equal(result.status, "invalid");
  assert.equal(auth.getStoredAccessToken(), null);
});

await test("T-AUTH-01-004 missing token is signed out", async () => {
  const result = await session.checkStoredSession(async (url) => {
    assert.equal(String(url), "http://localhost:3000/backend/auth/refresh");
    return jsonResponse(401, { detail: "Invalid refresh token" });
  });
  assert.equal(result.status, "missing");
});

await test("T-AUTH-01-005 unknown user clears session", async () => {
  auth.setAuthSession("orphan-token", { id: "gone", email: "gone@test.dev" });
  const result = await session.checkStoredSession(async () =>
    jsonResponse(401, { detail: "Unknown user" }),
  );
  assert.equal(result.status, "invalid");
  assert.equal(auth.getStoredAccessToken(), null);
});

await test("T-AUTH-01-007 offline startup keeps session", async () => {
  auth.setAuthSession("good-token", { id: "u1", email: "a@test.dev" });
  const result = await session.checkStoredSession(async () => {
    throw new TypeError("Failed to fetch");
  });
  assert.equal(result.status, "unavailable");
  assert.equal(result.message, session.SESSION_UNAVAILABLE_MESSAGE);
  assert.equal(auth.getStoredAccessToken(), "good-token");
});

await test("T-AUTH-01-008 server failure keeps session", async () => {
  auth.setAuthSession("good-token", { id: "u1", email: "a@test.dev" });
  const result = await session.checkStoredSession(async () => jsonResponse(503, { detail: "unavailable" }));
  assert.equal(result.status, "unavailable");
  assert.equal(auth.getStoredAccessToken(), "good-token");
});

await test("T-AUTH-01-009 raw bearer details map to recovery copy", async () => {
  assert.equal(api.toErrorMessage(new Error("Invalid bearer token")), session.SESSION_RECOVERY_MESSAGE);
  assert.equal(api.toErrorMessage("Missing bearer token"), session.SESSION_RECOVERY_MESSAGE);
  assert.equal(api.toErrorMessage("Unknown user"), session.SESSION_RECOVERY_MESSAGE);
  assert.equal(api.toErrorMessage("Canvas token expired"), "Canvas token expired");
});

await test("T-AUTH-01-010 Canvas 401 does not clear StudyFlows session", async () => {
  auth.setAuthSession("good-token", { id: "u1", email: "a@test.dev" });
  const request = session.captureSessionRequestContext();
  const cleared = session.handleUnauthorizedResponse(401, "Canvas authorization failed", request);
  assert.equal(cleared, false);
  assert.equal(auth.getStoredAccessToken(), "good-token");
});

await test("T-AUTH-01-011 concurrent session 401s clear once", async () => {
  auth.setAuthSession("good-token", { id: "u1", email: "a@test.dev" });
  const request = session.captureSessionRequestContext();
  const first = session.handleUnauthorizedResponse(401, "Invalid bearer token", request);
  const second = session.handleUnauthorizedResponse(401, "Invalid bearer token", request);
  assert.equal(first, true);
  assert.equal(second, false);
  assert.equal(auth.getStoredAccessToken(), null);
});

await test("T-AUTH-01-012 stale 401 after new login keeps new session", async () => {
  auth.setAuthSession("old-token", { id: "u1", email: "a@test.dev" });
  const stale = session.captureSessionRequestContext();
  auth.setAuthSession("new-token", { id: "u1", email: "a@test.dev" });
  const cleared = session.handleUnauthorizedResponse(401, "Invalid bearer token", stale);
  assert.equal(cleared, false);
  assert.equal(auth.getStoredAccessToken(), "new-token");
});

await test("T-AUTH-01-012b stale boot 401 does not clear a newer login", async () => {
  auth.setAuthSession("old-token", { id: "u1", email: "a@test.dev" });
  let release;
  const pending = new Promise((resolve) => {
    release = resolve;
  });
  const check = session.checkStoredSession(async (url, init) => {
    await pending;
    if (String(url).endsWith("/auth/refresh")) {
      return jsonResponse(401, { detail: "Invalid refresh token" });
    }
    const header = init?.headers?.Authorization;
    if (header === "Bearer new-token") {
      return jsonResponse(200, { id: "u1", email: "a@test.dev", name: "A" });
    }
    return jsonResponse(401, { detail: "Invalid bearer token" });
  });
  auth.setAuthSession("new-token", { id: "u1", email: "a@test.dev" });
  release();
  const result = await check;
  assert.equal(auth.getStoredAccessToken(), "new-token");
  assert.equal(result.status, "authenticated");
});

await test("T-AUTH-01-012c tokenless 401 does not clear a later login", async () => {
  const request = session.captureSessionRequestContext();
  assert.equal(request.token, null);
  auth.setAuthSession("new-token", { id: "u1", email: "a@test.dev" });
  const cleared = session.handleUnauthorizedResponse(401, "Missing bearer token", request);
  assert.equal(cleared, false);
  assert.equal(auth.getStoredAccessToken(), "new-token");
});

await test("remote clear still marks the session invalidated", async () => {
  auth.setAuthSession("old-token", { id: "u1", email: "a@test.dev" });
  const request = session.captureSessionRequestContext();
  auth.clearAuthSession();
  session.consumeSessionInvalidated();
  const cleared = session.handleUnauthorizedResponse(401, "Invalid bearer token", request);
  assert.equal(cleared, false);
  assert.equal(session.consumeSessionInvalidated(), true);
});

await test("T-AUTH-03-006 access tokens are not persisted in localStorage", async () => {
  auth.setAuthSession("memory-token", { id: "u1", email: "a@test.dev" });
  assert.equal(auth.getStoredAccessToken(), "memory-token");
  assert.equal(localStorage.getItem("aos_access_token"), null);
  assert.equal(localStorage.getItem("aos_session_present"), "1");
});

await test("StudyFlows session 401 clears current session", async () => {
  auth.setAuthSession("good-token", { id: "u1", email: "a@test.dev" });
  const request = session.captureSessionRequestContext();
  const cleared = session.handleUnauthorizedResponse(401, "Missing bearer token", request);
  assert.equal(cleared, true);
  assert.equal(auth.getStoredAccessToken(), null);
});

console.log(`passed ${passed}`);
