"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ErrorState, LoadingState } from "../../../components/async-state";
import { apiGet, toErrorMessage } from "../../../lib/api";
import type { LearningPath } from "../../../lib/types";

export default function LearningPathDetailPage() {
  const params = useParams<{ id: string }>();
  const [path, setPath] = useState<LearningPath | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const row = await apiGet<LearningPath>(`/learning-paths/${params.id}`);
        if (!cancelled) setPath(row);
      } catch (e) {
        if (!cancelled) setError(toErrorMessage(e));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [params.id]);

  if (error) return <ErrorState message={error} />;
  if (!path) return <LoadingState label="Loading path" />;

  return (
    <main style={{ padding: 24, maxWidth: 880 }}>
      <p>
        <Link href="/paths">Learning Paths</Link>
      </p>
      <h1>{path.title}</h1>
      <p>{path.description || "No description yet."}</p>
      <p>
        Kind: {path.kind} · Status: {path.status}
      </p>
      {path.objectives && path.objectives.length > 0 ? (
        <>
          <h2>Objectives</h2>
          <ul>
            {path.objectives.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </>
      ) : null}
      {path.prior_knowledge ? <p>Prior knowledge: {path.prior_knowledge}</p> : null}
      {path.prerequisites && path.prerequisites.length > 0 ? (
        <p>Prerequisites: {path.prerequisites.join(", ")}</p>
      ) : null}
      {path.curriculum && path.curriculum.length > 0 ? (
        <>
          <h2>Curriculum</h2>
          <ul>
            {path.curriculum.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </>
      ) : null}
      {path.weekly_minutes_budget != null ? <p>Weekly budget: {path.weekly_minutes_budget} minutes</p> : null}
      {path.estimated_effort_hours != null ? <p>Estimated effort: {path.estimated_effort_hours} hours</p> : null}
      {path.legacy_course_id ? (
        <p>
          Academic facade: <Link href={`/courses/${path.legacy_course_id}`}>Open course</Link>
        </p>
      ) : (
        <p>This path does not require a course or LMS.</p>
      )}
    </main>
  );
}
