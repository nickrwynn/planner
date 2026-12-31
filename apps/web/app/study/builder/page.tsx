"use client";

import { useEffect, useState } from "react";
import { ErrorState, LoadingState } from "../../../components/async-state";
import { apiGet, apiPut, toErrorMessage } from "../../../lib/api";

type Method = { method_id: string; method_version?: number; enabled?: boolean };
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

export default function StudyBuilderPage() {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const templates = await apiGet<Template[]>("/study-templates");
        const chosen = pickBuilderTemplate(templates);
        if (chosen) setDetail(await apiGet<Detail>(`/study-templates/${chosen.id}`));
      } catch (e) {
        setError(toErrorMessage(e));
      }
    })();
  }, []);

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
    setDetail({ ...detail, stages });
  }

  function addQuiz(stageKey: string) {
    if (!detail || saving) return;
    setDetail({
      ...detail,
      stages: detail.stages.map((stage) =>
        stage.key === stageKey
          ? { ...stage, methods: [...stage.methods, { method_id: "quiz", method_version: 1, enabled: true }] }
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
        stages: snapshot.stages,
      });
      setDetail((current) => {
        if (!current) return saved;
        const unchanged =
          current.name === snapshot.name && JSON.stringify(current.stages) === JSON.stringify(snapshot.stages);
        if (unchanged) return saved;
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
                <li key={`${method.method_id}-${idx}`}>
                  {method.method_id}{" "}
                  <button
                    type="button"
                    onClick={() => move(stage.key, idx, -1)}
                    aria-label={`Move ${method.method_id} up`}
                    disabled={saving}
                  >
                    Up
                  </button>
                  <button
                    type="button"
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
