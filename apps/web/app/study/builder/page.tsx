"use client";

import { useEffect, useRef, useState } from "react";
import { ErrorState, LoadingState } from "../../../components/async-state";
import { apiGet, apiPost, apiPut, toErrorMessage } from "../../../lib/api";

type Method = { method_id: string; method_version?: number; enabled?: boolean; uid?: string };
type Stage = { key: string; label: string; methods: Method[] };
type Template = {
  id: string;
  name: string;
  subject_family: string;
  user_id?: string | null;
  is_default?: boolean;
  source_template_id?: string | null;
};
type Detail = { id: string; name: string; version: number; stages: Stage[] };

function pickBuilderTemplate(templates: Template[]): Template | undefined {
  const generalDefault = templates.find((t) => t.subject_family === "general" && t.is_default);
  const ownedCopy = templates.find(
    (t) => t.subject_family === "general" && t.user_id && t.source_template_id === generalDefault?.id
  );
  if (ownedCopy) return ownedCopy;
  return generalDefault || templates[0];
}

function withMethodIds(detail: Detail): Detail {
  return {
    ...detail,
    stages: detail.stages.map((stage) => ({
      ...stage,
      methods: stage.methods.map((method, idx) => ({
        ...method,
        uid: method.uid || `${stage.key}-${method.method_id}-${idx}-${Math.random().toString(36).slice(2, 8)}`,
      })),
    })),
  };
}

type LegacyStep = { action?: string; gate?: boolean; on_fail?: string };
type CourseRow = { id: string };
type StudyFlowRow = { active_run?: { progress_json?: { flow_template?: { steps?: LegacyStep[] } } | null } | null };

const DEFAULT_LEGACY_ACTIONS = ["comment", "sample_problem", "summarize", "flashcards", "hide_recall_summarize", "quiz"];

function legacyFingerprint(steps: LegacyStep[]): string {
  return JSON.stringify(steps.map((step) => [step.action || "", Boolean(step.gate), step.on_fail || ""]));
}

function isDefaultLegacyTemplate(steps: LegacyStep[]): boolean {
  const defaults: LegacyStep[] = DEFAULT_LEGACY_ACTIONS.map((action, idx) => ({
    action,
    gate: idx === DEFAULT_LEGACY_ACTIONS.length - 1,
    on_fail: idx === DEFAULT_LEGACY_ACTIONS.length - 1 ? "restart_sequence" : undefined,
  }));
  return legacyFingerprint(steps) === legacyFingerprint(defaults);
}

async function importLegacySteps(markerKey: string, name: string, steps: LegacyStep[]): Promise<void> {
  const fingerprint = legacyFingerprint(steps);
  const previous = localStorage.getItem(markerKey);
  if (previous === fingerprint || previous === `pending:${fingerprint}`) return;
  localStorage.setItem(markerKey, `pending:${fingerprint}`);
  try {
    await apiPost("/study-templates/import-legacy", { name, steps });
    localStorage.setItem(markerKey, fingerprint);
  } catch {
    if (localStorage.getItem(markerKey) === `pending:${fingerprint}`) localStorage.removeItem(markerKey);
  }
}

async function importStoredLegacyTemplates(): Promise<void> {
  if (typeof window === "undefined") return;
  const keys: string[] = [];
  for (let i = 0; i < localStorage.length; i += 1) {
    const key = localStorage.key(i);
    if (key?.startsWith("studyflow_template:") && !key.endsWith(":imported")) keys.push(key);
  }
  for (const key of keys) {
    try {
      const parsed = JSON.parse(localStorage.getItem(key) || "") as { steps?: LegacyStep[] };
      const steps = (parsed.steps || []).filter((step) => step?.action);
      if (!steps.length || isDefaultLegacyTemplate(steps)) continue;
      const courseId = key.slice("studyflow_template:".length);
      await importLegacySteps(`${key}:imported`, `Imported ${courseId.slice(0, 8)}`, steps);
    } catch {
      // Leave the stored template in place so a later visit can retry the import.
    }
  }
  try {
    const courses = await apiGet<CourseRow[]>("/courses");
    for (const course of courses) {
      try {
        const flow = await apiGet<StudyFlowRow>(`/study-flows/by-course/${course.id}`);
        const steps = (flow.active_run?.progress_json?.flow_template?.steps || []).filter((step) => step?.action);
        if (!steps.length || isDefaultLegacyTemplate(steps)) continue;
        await importLegacySteps(`studyflow_progress:${course.id}:imported`, `Imported progress ${course.id.slice(0, 8)}`, steps);
      } catch {
        // A missing course flow should not block the other imports.
      }
    }
  } catch {
    // Course listing can fail independently of localStorage import.
  }
}

export default function StudyBuilderPage() {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const pendingFocus = useRef<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        await importStoredLegacyTemplates();
        const templates = await apiGet<Template[]>("/study-templates");
        const chosen = pickBuilderTemplate(templates);
        if (chosen) setDetail(withMethodIds(await apiGet<Detail>(`/study-templates/${chosen.id}`)));
      } catch (e) {
        setError(toErrorMessage(e));
      }
    })();
  }, []);

  useEffect(() => {
    if (!pendingFocus.current) return;
    const node = document.querySelector<HTMLButtonElement>(`[data-focus-id="${pendingFocus.current}"]`);
    node?.focus();
    pendingFocus.current = null;
  }, [detail]);

  function move(stageKey: string, index: number, delta: number) {
    if (!detail || saving) return;
    const stages = detail.stages.map((stage) => {
      if (stage.key !== stageKey) return stage;
      const methods = [...stage.methods];
      const next = index + delta;
      if (next < 0 || next >= methods.length) return stage;
      const [item] = methods.splice(index, 1);
      methods.splice(next, 0, item);
      return { ...stage, methods };
    });
    const moved = detail.stages.find((stage) => stage.key === stageKey)?.methods[index];
    if (moved?.uid) pendingFocus.current = `${moved.uid}-${delta < 0 ? "up" : "down"}`;
    setDetail({ ...detail, stages });
  }

  function addQuiz(stageKey: string) {
    if (!detail || saving) return;
    setDetail({
      ...detail,
      stages: detail.stages.map((stage) =>
        stage.key === stageKey
          ? {
              ...stage,
              methods: [
                ...stage.methods,
                {
                  method_id: "quiz",
                  method_version: 1,
                  enabled: true,
                  uid: `${stageKey}-quiz-${stage.methods.length}-${Math.random().toString(36).slice(2, 8)}`,
                },
              ],
            }
          : stage
      ),
    });
  }

  async function save() {
    if (!detail || saving) return;
    const snapshot = detail;
    setSaving(true);
    setError(null);
    try {
      const saved = await apiPut<Detail>(`/study-templates/${snapshot.id}`, {
        name: snapshot.name,
        stages: snapshot.stages.map((stage) => ({
          ...stage,
          methods: stage.methods.map(({ uid: _uid, ...method }) => method),
        })),
      });
      setDetail((current) => {
        if (!current) return withMethodIds(saved);
        const unchanged =
          current.name === snapshot.name && JSON.stringify(current.stages) === JSON.stringify(snapshot.stages);
        if (unchanged) return withMethodIds(saved);
        return { ...current, id: saved.id, version: saved.version };
      });
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setSaving(false);
    }
  }

  if (!detail && error) return <ErrorState message={error} />;
  if (!detail) return <LoadingState label="Loading builder" />;

  return (
    <main style={{ padding: 24 }}>
      <h1>StudyFlow builder</h1>
      <p>Six stages stay in order. Use buttons to reorder; drag is optional later.</p>
      {error ? <ErrorState message={error} /> : null}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
        {detail.stages.map((stage) => (
          <section key={stage.key} style={{ border: "1px solid #d1d5db", padding: 8 }}>
            <h2>{stage.label}</h2>
            <ul>
              {stage.methods.map((method, idx) => (
                <li key={method.uid || `${method.method_id}-${idx}`}>
                  {method.method_id}{" "}
                  <button
                    type="button"
                    data-focus-id={`${method.uid}-up`}
                    onClick={() => move(stage.key, idx, -1)}
                    aria-label={`Move ${method.method_id} up`}
                    disabled={saving}
                  >
                    Up
                  </button>
                  <button
                    type="button"
                    data-focus-id={`${method.uid}-down`}
                    onClick={() => move(stage.key, idx, 1)}
                    aria-label={`Move ${method.method_id} down`}
                    disabled={saving}
                  >
                    Down
                  </button>
                </li>
              ))}
            </ul>
            <button type="button" onClick={() => addQuiz(stage.key)} disabled={saving}>
              Add quiz
            </button>
          </section>
        ))}
      </div>
      <button type="button" onClick={() => void save()} disabled={saving}>
        {saving ? "Saving…" : "Save new version"}
      </button>
    </main>
  );
}
