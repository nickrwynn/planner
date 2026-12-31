"use client";

import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import LoginForm from "../app/login/login-form";
import { AUTH_TOKEN_KEY, AUTH_USER_KEY, getStoredAccessToken, isBearerAuthMode } from "../lib/auth";
import {
  checkStoredSession,
  consumeSessionInvalidated,
  SESSION_RECOVERY_MESSAGE,
  SESSION_UNAVAILABLE_MESSAGE,
} from "../lib/session";
import { AgentDock } from "./agent-dock";
import { AppNav } from "./AppNav";
import { InputModeProvider } from "./pen-keyboard-bridge";

type SessionGate = "boot" | "login" | "ready" | "unavailable";

function isAuthStorageKey(key: string | null): boolean {
  return key == null || key === AUTH_TOKEN_KEY || key === AUTH_USER_KEY;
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
  const validateSeq = useRef(0);
  const gateRef = useRef(gate);
  gateRef.current = gate;

  const validateSession = useCallback(async () => {
    const seq = ++validateSeq.current;
    if (!bearer || isOauthDone) {
      setGate("ready");
      return;
    }
    const token = getStoredAccessToken();
    if (!token) {
      if (consumeSessionInvalidated()) {
        setRecoveryNotice(SESSION_RECOVERY_MESSAGE);
      }
      setGate("login");
      return;
    }
    // Keep the signed-in shell mounted during later rechecks so navigation and
    // cross-tab storage writes do not flash the boot screen.
    if (gateRef.current !== "ready") {
      setGate("boot");
    }
    const result = await checkStoredSession();
    if (seq !== validateSeq.current) return;
    if (result.status === "authenticated") {
      setRecoveryNotice(null);
      setGate("ready");
      return;
    }
    if (result.status === "unavailable") {
      setUnavailableMessage(result.message);
      setGate("unavailable");
      return;
    }
    setRecoveryNotice(SESSION_RECOVERY_MESSAGE);
    setGate("login");
  }, [bearer, isOauthDone]);

  useEffect(() => {
    void validateSession();
    const onAuthChanged = () => {
      void validateSession();
    };
    const onStorage = (event: StorageEvent) => {
      if (!isAuthStorageKey(event.key)) return;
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
    <InputModeProvider>
      <div className="appShell">
        <aside className="sidebar">
          <div className="brandMark">StudyFlows</div>
          <AppNav />
        </aside>
        <div className="mainPane">{children}</div>
        <AgentDock />
      </div>
    </InputModeProvider>
  );
}
