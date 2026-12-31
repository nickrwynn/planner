"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorState, LoadingState } from "../../../components/async-state";
import { apiGet, toErrorMessage } from "../../../lib/api";

type Stage = { key: string; label: string };
type Template = { id: string; name: string; subject_family: string; is_default?: boolean; user_id?: string | null };
type TemplateDetail = {
  name: string;
  stages: { key: string; label: string; methods: { method_id: string }[] }[];
};

export default function StudyTemplatesPage() {
  const [stages, setStages] = useState<Stage[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [detail, setDetail] = useState<TemplateDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [stageRows, templateRows] = await Promise.all([
          apiGet<Stage[]>("/study-stages"),
          apiGet<Template[]>("/study-templates"),
        ]);
        setStages(stageRows);
        setTemplates(templateRows);
        const general =
          templateRows.find((t) => t.subject_family === "general" && t.is_default) ||
          templateRows.find((t) => t.subject_family === "general" && !t.user_id) ||
          templateRows[0];
        if (general) setDetail(await apiGet<TemplateDetail>(`/study-templates/${general.id}`));
      } catch (e) {
        setError(toErrorMessage(e));
      }
    })();
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!detail) return <LoadingState label="Loading six-stage templates" />;

  return (
    <main style={{ padding: 24 }}>
      <h1>Six-stage StudyFlows</h1>
      <p>Stages stay in this order. Methods can appear in more than one stage.</p>
      <p>
        <Link href="/study/builder">Open builder</Link>
      </p>
      <ol>
        {stages.map((stage) => (
          <li key={stage.key}>{stage.label}</li>
        ))}
      </ol>
      <h2>{detail.name}</h2>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12 }}>
        {detail.stages.map((stage) => (
          <section key={stage.key} style={{ border: "1px solid #d1d5db", padding: 8 }}>
            <h3>{stage.label}</h3>
            <ul>
              {stage.methods.map((method, idx) => (
                <li key={`${method.method_id}-${idx}`}>{method.method_id}</li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <h2>Default templates</h2>
      <ul>
        {templates.map((t) => (
          <li key={t.id}>
            {t.name} ({t.subject_family})
          </li>
        ))}
      </ul>
    </main>
  );
}
