"use client";

import { useState } from "react";
import { apiPost, toErrorMessage } from "../lib/api";

type Alternative = {
  id: string;
  profile: string;
  status: string;
  sessions: { title: string; start: string; end: string; task_id?: string }[];
  calendar_version: number;
};

type AlternativesResponse = {
  alternatives: Alternative[];
  count: number;
  message?: string | null;
  calendar_version: number;
};

const SCOPES = [
  { id: "find_a_spot", label: "Find a spot" },
  { id: "local", label: "Adjust locally" },
  { id: "today", label: "Replan today" },
  { id: "week", label: "Replan this week" },
  { id: "everything", label: "Replan everything" },
] as const;

function horizon(scope: string) {
  const start = new Date();
  if (scope === "today") {
    const end = new Date(start);
    end.setHours(23, 59, 59, 999);
    return { horizon_start: start.toISOString(), horizon_end: end.toISOString() };
  }
  const days = scope === "local" ? 1 : 7;
  const end = new Date(start.getTime() + days * 24 * 60 * 60 * 1000);
  return { horizon_start: start.toISOString(), horizon_end: end.toISOString() };
}

export function CalendarAssistant({ onCommitted }: { onCommitted?: () => void }) {
  const [text, setText] = useState("");
  const [scope, setScope] = useState<(typeof SCOPES)[number]["id"]>("week");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [assumptions, setAssumptions] = useState<string[]>([]);
  const [questions, setQuestions] = useState<string[]>([]);
  const [alternatives, setAlternatives] = useState<Alternative[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  async function generate() {
    setBusy(true);
    setError(null);
    try {
      const intent = await apiPost<{
        assumptions?: string[];
        clarification_needed?: boolean;
        clarification_questions?: string[];
        scope?: string | null;
      }>("/calendar/intent", { text });
      setAssumptions(intent.assumptions || []);
      const needsClarification = Boolean(intent.clarification_needed);
      setQuestions(needsClarification ? intent.clarification_questions || [] : []);
      if (needsClarification) {
        setAlternatives([]);
        setSelected(null);
        setMessage("Answer the clarification before generating a schedule.");
        return;
      }
      const parsedScope = SCOPES.some((item) => item.id === intent.scope) ? (intent.scope as typeof scope) : scope;
      if (parsedScope !== scope) setScope(parsedScope);
      const generated = await apiPost<AlternativesResponse>("/calendar/alternatives", {
        ...horizon(parsedScope),
        text,
        scope: parsedScope,
      });
      setAlternatives(generated.alternatives || []);
      setMessage(generated.message || null);
      setSelected(generated.alternatives?.[0]?.id || null);
    } catch (err) {
      setError(toErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function approve() {
    if (!selected) return;
    const alt = alternatives.find((a) => a.id === selected);
    if (!alt) return;
    setBusy(true);
    setError(null);
    try {
      await apiPost(`/calendar/proposals/${selected}/approve`, { expected_version: alt.calendar_version });
      setAlternatives([]);
      setMessage("Schedule approved.");
      onCommitted?.();
    } catch (err) {
      setError(toErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function reject() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await apiPost(`/calendar/proposals/${selected}/reject`, {});
      setAlternatives((prev) => prev.filter((a) => a.id !== selected));
      setSelected(null);
      setMessage("Proposal rejected. Accepted calendar unchanged.");
    } catch (err) {
      setError(toErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const current = alternatives.find((a) => a.id === selected) || null;

  return (
    <section className="card" aria-label="Calendar assistant" style={{ display: "grid", gap: 10 }}>
      <div style={{ fontWeight: 700 }}>Scheduling assistant</div>
      <p style={{ margin: 0, color: "var(--fg-muted)", fontSize: 13 }}>
        Describe work, deadlines, and constraints. Proposals stay drafts until you approve. Manual calendar editing stays available.
      </p>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder='e.g. "I have an exam Friday and homework due Wednesday."'
        rows={3}
        style={{ padding: 8, width: "100%" }}
      />
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        {SCOPES.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setScope(item.id)}
            aria-pressed={scope === item.id}
            style={{
              padding: "6px 10px",
              border: scope === item.id ? "2px solid var(--accent, #2563eb)" : "1px solid var(--border, #ccc)",
            }}
          >
            {item.label}
          </button>
        ))}
      </div>
      <button type="button" onClick={generate} disabled={busy || !text.trim()} style={{ width: "fit-content", padding: "8px 12px" }}>
        Generate alternatives
      </button>
      {error ? <div role="alert">{error}</div> : null}
      {questions.length ? (
        <div>
          <strong>Need a detail:</strong>
          <ul>
            {questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {assumptions.length ? (
        <div>
          <strong>Assumptions</strong>
          <ul>
            {assumptions.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {message ? <div>{message}</div> : null}
      {alternatives.length ? (
        <div style={{ display: "grid", gap: 8 }}>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {alternatives.map((alt) => (
              <button
                key={alt.id}
                type="button"
                onClick={() => setSelected(alt.id)}
                style={{
                  padding: "6px 10px",
                  background: selected === alt.id ? "rgba(37,99,235,0.12)" : "transparent",
                }}
              >
                {alt.profile} · draft
              </button>
            ))}
          </div>
          {current ? (
            <div
              data-proposal="draft"
              style={{
                border: "2px dashed #2563eb",
                borderRadius: 8,
                padding: 10,
                background: "rgba(37,99,235,0.06)",
              }}
            >
              <div style={{ fontWeight: 600, marginBottom: 6 }}>Proposed ({current.profile}) — not accepted yet</div>
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {current.sessions.map((session, idx) => (
                  <li key={`${session.start}-${idx}`}>
                    {session.title}: {new Date(session.start).toLocaleString()} – {new Date(session.end).toLocaleTimeString()}
                  </li>
                ))}
              </ul>
              <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                <button type="button" onClick={approve} disabled={busy}>
                  Approve
                </button>
                <button type="button" onClick={reject} disabled={busy}>
                  Reject
                </button>
              </div>
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
