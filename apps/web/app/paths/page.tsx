"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "../../components/async-state";
import { apiGet, apiPost, toErrorMessage } from "../../lib/api";
import type { LearningPath } from "../../lib/types";

export default function LearningPathsPage() {
  const [paths, setPaths] = useState<LearningPath[]>([]);
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState("general");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function refresh() {
    setError(null);
    setLoading(true);
    try {
      setPaths(await apiGet<LearningPath[]>("/learning-paths"));
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    try {
      await apiPost("/learning-paths", { title: title.trim(), kind });
      setTitle("");
      await refresh();
    } catch (err) {
      setError(toErrorMessage(err));
    }
  }

  return (
    <main style={{ padding: 24, maxWidth: 880 }}>
      <h1>Learning Paths</h1>
      <p>Organize academic courses and nonacademic skills. Canvas is optional.</p>
      <form onSubmit={onCreate} style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Learn Piano"
          aria-label="Path title"
        />
        <select value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Path kind">
          <option value="general">General</option>
          <option value="academic_course">Academic course</option>
          <option value="creative">Creative</option>
          <option value="language">Language</option>
          <option value="physical">Physical skill</option>
        </select>
        <button type="submit">Create path</button>
      </form>
      {loading ? <LoadingState label="Loading paths" /> : null}
      {error ? <ErrorState message={error} /> : null}
      {!loading && paths.length === 0 ? <EmptyState message="No learning paths yet." /> : null}
      <ul>
        {paths.map((path) => (
          <li key={path.id} style={{ marginBottom: 8 }}>
            <Link href={`/paths/${path.id}`}>{path.title}</Link>
            {path.legacy_course_id ? (
              <>
                {" "}
                · <Link href={`/courses/${path.legacy_course_id}`}>Open course</Link>
              </>
            ) : null}
            <div style={{ color: "#4b5563", fontSize: 14 }}>
              {path.kind} · {path.source}
            </div>
          </li>
        ))}
      </ul>
      <p>
        Academic courses remain available under <Link href="/courses">Courses</Link>.
      </p>
    </main>
  );
}
