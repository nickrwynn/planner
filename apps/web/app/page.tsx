"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "../components/async-state";
import { apiGet, toErrorMessage } from "../lib/api";
import type { Course, LearningPath, Resource, Task } from "../lib/types";

type PlannerNext = {
  task: Task | null;
  reasons: string[];
};

type PlannerUpcoming = {
  tasks: Task[];
};

type InProgressFlow = {
  course_id: string;
  course_name: string;
  run_id?: string | null;
  resource_id?: string | null;
  excerpt_id?: string | null;
  page?: number | null;
  label: string;
  detail: string;
};

function flowHref(item: InProgressFlow): string {
  const params = new URLSearchParams();
  if (item.run_id) params.set("run_id", item.run_id);
  if (item.excerpt_id) params.set("excerpt_id", item.excerpt_id);
  if (item.page != null) params.set("page", String(item.page));
  if (item.resource_id) params.set("resource_id", item.resource_id);
  const qs = params.toString();
  return `/courses/${item.course_id}/study-flows${qs ? `?${qs}` : ""}`;
}

async function apiGetAll<T>(path: string, pageSize = 100): Promise<T[]> {
  const rows: T[] = [];
  let offset = 0;
  for (;;) {
    const sep = path.includes("?") ? "&" : "?";
    const page = await apiGet<T[]>(`${path}${sep}limit=${pageSize}&offset=${offset}`);
    rows.push(...page);
    if (page.length < pageSize) return rows;
    offset += pageSize;
  }
}

function taskHref(task: Task): string {
  return task.course_id ? `/courses/${task.course_id}/tasks` : "/tasks?scope=personal";
}

function pathHref(path: LearningPath): string {
  return path.legacy_course_id ? `/courses/${path.legacy_course_id}` : `/paths/${path.id}`;
}

export default function Home() {
  const router = useRouter();
  const [courses, setCourses] = useState<Course[]>([]);
  const [paths, setPaths] = useState<LearningPath[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [resources, setResources] = useState<Resource[]>([]);
  const [planner, setPlanner] = useState<PlannerNext>({ task: null, reasons: [] });
  const [upcomingPlan, setUpcomingPlan] = useState<PlannerUpcoming>({ tasks: [] });
  const [flows, setFlows] = useState<InProgressFlow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refresh = useCallback(async () => {
    setError(null);
    setIsLoading(true);
    try {
      const [nextCourses, nextPaths, nextTasks, nextResources, nextPlanner, nextUpcoming, nextFlows] = await Promise.all([
        apiGet<Course[]>("/courses"),
        apiGet<LearningPath[]>("/learning-paths").catch(() => []),
        apiGetAll<Task>("/tasks"),
        apiGetAll<Resource>("/resources"),
        apiGet<PlannerNext>("/planner/next"),
        apiGet<PlannerUpcoming>("/planner/upcoming?limit=8"),
        apiGet<InProgressFlow[]>("/study-flows/in-progress").catch(() => []),
      ]);
      setCourses(nextCourses);
      setPaths(nextPaths);
      setTasks(nextTasks);
      setResources(nextResources);
      setPlanner(nextPlanner);
      setUpcomingPlan(nextUpcoming);
      setFlows(nextFlows);
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const canvas = new URLSearchParams(window.location.search).get("canvas");
    if (canvas === "connected" || canvas === "error") {
      router.replace(`/settings?canvas=${encodeURIComponent(canvas)}`);
    }
  }, [router]);

  const openTasks = useMemo(() => tasks.filter((t) => t.status !== "done"), [tasks]);
  const doneTasks = tasks.length - openTasks.length;
  const upcoming = upcomingPlan.tasks.length > 0 ? upcomingPlan.tasks : openTasks.slice(0, 8);
  const courseName = useMemo(() => {
    const map = new Map(courses.map((c) => [c.id, c.name]));
    return (id: string | null | undefined) => (id ? map.get(id) ?? "Course" : "Personal");
  }, [courses]);
  const continueFrom = paths[0]
    ? { href: pathHref(paths[0]), label: paths[0].title }
    : courses[0]
      ? { href: `/courses/${courses[0].id}`, label: courses[0].name }
      : null;
  const dueSoon = upcoming.filter((t) => t.due_at).length;
  const scheduleNote =
    openTasks.length === 0
      ? "No open work is waiting. The current schedule looks clear."
      : dueSoon >= 5
        ? "Several dated items are coming up. Check Calendar before adding more."
        : "Open work fits a short Today list. Use Calendar to place study time.";

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ margin: 0 }}>Today</h1>
        <p className="pageIntro">What to do, what to learn, and whether the day looks realistic.</p>
      </div>

      {isLoading ? <LoadingState label="Loading today..." /> : null}
      {!isLoading && error ? <ErrorState title="Today unavailable" message={error} onRetry={refresh} /> : null}

      {!isLoading && !error ? (
        <>
          <section className="card" aria-labelledby="todo-heading">
            <h2 id="todo-heading" style={{ marginTop: 0, fontSize: 18 }}>
              What do I need to do?
            </h2>
            {upcoming.length === 0 ? (
              <EmptyState message="Nothing is due. Add a task from Calendar or a learning path." />
            ) : (
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {upcoming.slice(0, 6).map((t) => (
                  <li key={t.id} style={{ marginBottom: 8 }}>
                    <Link href={taskHref(t)} style={{ fontWeight: 700 }}>
                      {t.title}
                    </Link>
                    <div style={{ color: "var(--fg-muted)", fontSize: 12 }}>
                      {courseName(t.course_id)}
                      {t.due_at ? ` · ${new Date(t.due_at).toLocaleString()}` : " · No due date"}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card" aria-labelledby="learn-heading">
            <h2 id="learn-heading" style={{ marginTop: 0, fontSize: 18 }}>
              What should I learn?
            </h2>
            {flows.length > 0 ? (
              <ul style={{ margin: 0, paddingLeft: 18 }}>
                {flows.slice(0, 4).map((flow) => (
                  <li key={flow.run_id ?? `${flow.course_id}-${flow.resource_id ?? ""}-${flow.excerpt_id ?? ""}-${flow.label}`}>
                    <Link href={flowHref(flow)}>{flow.label}</Link>
                    <div style={{ color: "var(--fg-muted)", fontSize: 12 }}>{flow.detail}</div>
                  </li>
                ))}
              </ul>
            ) : continueFrom ? (
              <p style={{ margin: 0 }}>
                Continue from <Link href={continueFrom.href}>{continueFrom.label}</Link> or open Study.
              </p>
            ) : (
              <EmptyState message="Add a learning path, then start a StudyFlow from a reading." />
            )}
          </section>

          <section className="card" aria-labelledby="next-heading">
            <h2 id="next-heading" style={{ marginTop: 0, fontSize: 18 }}>
              What should I do next?
            </h2>
            {planner.task ? (
              <div style={{ display: "grid", gap: 6 }}>
                <div style={{ fontWeight: 700 }}>{planner.task.title}</div>
                {planner.reasons.length ? (
                  <div style={{ color: "var(--fg-muted)", fontSize: 12 }}>{planner.reasons.join(" · ")}</div>
                ) : null}
                <Link href="/calendar" className="mutedLink">
                  Open Calendar →
                </Link>
              </div>
            ) : (
              <EmptyState message="You're clear — no recommended next task right now." />
            )}
          </section>

          <section className="card" aria-labelledby="progress-heading">
            <h2 id="progress-heading" style={{ marginTop: 0, fontSize: 18 }}>
              How am I progressing?
            </h2>
            <p style={{ margin: 0 }}>
              {doneTasks} completed task{doneTasks === 1 ? "" : "s"}, {openTasks.length} still open, {resources.length}{" "}
              library item{resources.length === 1 ? "" : "s"}. Completion is activity, not demonstrated competence.
            </p>
            <Link href="/insights" className="mutedLink">
              Open Insights
            </Link>
          </section>

          <section className="card" aria-labelledby="realism-heading">
            <h2 id="realism-heading" style={{ marginTop: 0, fontSize: 18 }}>
              Is my schedule realistic?
            </h2>
            <p style={{ margin: 0 }}>{scheduleNote}</p>
            <Link href="/calendar" className="mutedLink">
              Open Calendar →
            </Link>
          </section>
        </>
      ) : null}
    </div>
  );
}
