"use client";

import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import LoginForm from "../app/login/login-form";
import {
  AUTH_SESSION_MARKER_KEY,
  AUTH_USER_KEY,
  getStoredAccessToken,
  getStoredAuthUser,
  hasRefreshSessionMarker,
  isBearerAuthMode,
} from "../lib/auth";
import {
  checkStoredSession,
  consumeSessionInvalidated,
  syncSessionFromStorage,
  SESSION_RECOVERY_MESSAGE,
  SESSION_UNAVAILABLE_MESSAGE,
} from "../lib/session";
import { AgentDock } from "./agent-dock";
import { AppNav } from "./AppNav";
import { InputModeProvider } from "./pen-keyboard-bridge";

type SessionGate = "boot" | "login" | "ready" | "unavailable";

function isAuthStorageKey(key: string | null): boolean {
  return key == null || key === AUTH_SESSION_MARKER_KEY || key === AUTH_USER_KEY;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const path = pathname || "/";
  const bearer = isBearerAuthMode();
  const isOauthDone = path === "/oauth/done";
  // Read the token only after mount; the server can't see localStorage and a
  // mismatched first client render breaks hydration.
  const [gate, setGate] = useState<SessionGate>(bearer ? "boot" : "ready");
  const [recoveryNotice, setRecoveryNotice] = useState<string | null>(null);
  const [unavailableMessage, setUnavailableMessage] = useState(SESSION_UNAVAILABLE_MESSAGE);
  const [workspaceKey, setWorkspaceKey] = useState("anon");
  const validateSeq = useRef(0);
  const gateRef = useRef(gate);
  const validatedTokenRef = useRef<string | null>(null);
  const validatedUserIdRef = useRef<string | null>(null);
  gateRef.current = gate;

  const validateSession = useCallback(async () => {
    const seq = ++validateSeq.current;
    if (!bearer || isOauthDone) {
      setGate("ready");
      return;
    }
    const token = getStoredAccessToken();
    if (!token && !hasRefreshSessionMarker() && gateRef.current !== "boot") {
      const wasSignedIn = gateRef.current === "ready";
      validatedTokenRef.current = null;
      validatedUserIdRef.current = null;
      setWorkspaceKey("anon");
      if (consumeSessionInvalidated()) {
        setRecoveryNotice(SESSION_RECOVERY_MESSAGE);
      } else if (wasSignedIn) {
        setRecoveryNotice(null);
      }
      setGate("login");
      return;
    }
    const tokenChanged = validatedTokenRef.current !== null && validatedTokenRef.current !== token;
    const sameUserRefresh =
      tokenChanged &&
      validatedUserIdRef.current !== null &&
      getStoredAuthUser()?.id === validatedUserIdRef.current;
    // Keep the signed-in shell mounted for same-session rechecks and same-user
    // access-token refresh. If another tab replaced the account, hide the
    // previous workspace until /auth/me returns.
    if (gateRef.current !== "ready" || (tokenChanged && !sameUserRefresh)) {
      setGate("boot");
    }
    const result = await checkStoredSession();
    if (seq !== validateSeq.current) return;
    if (result.status === "authenticated") {
      consumeSessionInvalidated();
      setWorkspaceKey((current) => (current === result.user.id ? current : result.user.id));
      validatedTokenRef.current = getStoredAccessToken();
      validatedUserIdRef.current = result.user.id;
      setRecoveryNotice(null);
      setGate("ready");
      return;
    }
    if (result.status === "unavailable") {
      setUnavailableMessage(result.message);
      setGate("unavailable");
      return;
    }
    validatedTokenRef.current = null;
    validatedUserIdRef.current = null;
    setWorkspaceKey("anon");
    if (result.status === "missing") {
      if (consumeSessionInvalidated()) {
        setRecoveryNotice(SESSION_RECOVERY_MESSAGE);
      }
    } else {
      setRecoveryNotice(SESSION_RECOVERY_MESSAGE);
    }
    setGate("login");
  }, [bearer, isOauthDone]);

  useEffect(() => {
    void validateSession();
    const onAuthChanged = () => {
      void validateSession();
    };
    const onStorage = (event: StorageEvent) => {
      if (!isAuthStorageKey(event.key)) return;
      syncSessionFromStorage();
      void validateSession();
    };
    window.addEventListener("aos-auth-changed", onAuthChanged);
    window.addEventListener("storage", onStorage);
    return () => {
      window.removeEventListener("aos-auth-changed", onAuthChanged);
      window.removeEventListener("storage", onStorage);
    };
  }, [validateSession]);

  if (bearer && !isOauthDone && gate === "boot") {
    return (
      <main className="authPage">
        <div className="authCard" data-testid="session-check">
          <h1>StudyFlows</h1>
          <p className="authLead">Checking your session…</p>
        </div>
      </main>
    );
  }

  if (bearer && !isOauthDone && gate === "unavailable") {
    return (
      <main className="authPage">
        <div className="authCard" data-testid="session-unavailable">
          <h1>StudyFlows</h1>
          <p className="authLead">{unavailableMessage}</p>
          <button type="button" className="authRetry" onClick={() => void validateSession()}>
            Try again
          </button>
        </div>
      </main>
    );
  }

  if (bearer && !isOauthDone && gate === "login") {
    return <LoginForm notice={recoveryNotice} />;
  }

  if (path === "/login" || isOauthDone) {
    return <>{children}</>;
  }

  return (
    <InputModeProvider key={workspaceKey}>
      <div className="appShell">
        <a className="skipLink" href="#main-content">
          Skip to content
        </a>
        <aside className="sidebar">
          <div className="brandMark">StudyFlows</div>
          <AppNav />
        </aside>
        <div className="mainPane" id="main-content">
          {children}
        </div>
        <AgentDock />
      </div>
    </InputModeProvider>
  );
}
