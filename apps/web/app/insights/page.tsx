"use client";

import { useEffect, useMemo, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "../../components/async-state";
import { apiGet, toErrorMessage } from "../../lib/api";
import type { Course, Task } from "../../lib/types";

export default function InsightsPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void (async () => {
      try {
        const [nextCourses, nextTasks] = await Promise.all([
          apiGet<Course[]>("/courses"),
          apiGet<Task[]>("/tasks?limit=100&offset=0"),
        ]);
        setCourses(nextCourses);
        setTasks(nextTasks);
      } catch (e) {
        setError(toErrorMessage(e));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const done = useMemo(() => tasks.filter((t) => t.status === "done").length, [tasks]);
  const open = tasks.length - done;

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ margin: 0 }}>Insights</h1>
        <p className="pageIntro">
          These figures are activity completion, not academic grades or demonstrated competence.
        </p>
      </div>
      {loading ? <LoadingState label="Loading insights..." /> : null}
      {error ? <ErrorState title="Insights unavailable" message={error} /> : null}
      {!loading && !error && tasks.length === 0 && courses.length === 0 ? (
        <EmptyState message="Insights appear after you add learning paths and tasks." />
      ) : null}
      {!loading && !error ? (
        <div className="card" data-testid="content-state" style={{ display: "grid", gap: 8 }}>
          <div>Learning paths: {courses.length}</div>
          <div>Open tasks: {open}</div>
          <div>Completed tasks: {done}</div>
        </div>
      ) : null}
    </div>
  );
}
