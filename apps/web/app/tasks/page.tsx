"use client";

import { useEffect, useRef, useState } from "react";
import { ContentState, EmptyState, ErrorState, LoadingState } from "../../components/async-state";
import { apiDelete, apiGet, apiPatch, apiPost, toErrorMessage } from "../../lib/api";
import type { Course, Task } from "../../lib/types";

const ALL_TASKS = "__all__";
const PERSONAL_TASKS = "__personal__";

function initialScope(): string {
  if (typeof window === "undefined") return ALL_TASKS;
  return new URLSearchParams(window.location.search).get("scope") === "personal" ? PERSONAL_TASKS : ALL_TASKS;
}

async function fetchTaskPages(path: string): Promise<Task[]> {
  const rows: Task[] = [];
  const limit = 200;
  let offset = 0;
  while (true) {
    const join = path.includes("?") ? "&" : "?";
    const page = await apiGet<Task[]>(`${path}${join}limit=${limit}&offset=${offset}`);
    rows.push(...page);
    if (page.length < limit) return rows;
    offset += limit;
  }
}

export default function TasksPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [courseId, setCourseId] = useState<string>(ALL_TASKS);
  const [title, setTitle] = useState("");
  const [taskType, setTaskType] = useState("assignment");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const refreshSeq = useRef(0);
  const courseIdRef = useRef(courseId);
  courseIdRef.current = courseId;

  async function refresh(selected = courseIdRef.current) {
    const requestId = ++refreshSeq.current;
    setError(null);
    setIsLoading(true);
    try {
      const cs = await apiGet<Course[]>("/courses");
      let rows: Task[];
      if (selected === PERSONAL_TASKS) {
        rows = (await fetchTaskPages("/tasks")).filter((task) => !task.course_id);
      } else if (selected && selected !== ALL_TASKS) {
        rows = await fetchTaskPages(`/courses/${selected}/tasks`);
      } else {
        rows = await fetchTaskPages("/tasks");
      }
      if (requestId !== refreshSeq.current) return;
      setCourses(cs);
      setTasks(rows);
    } catch (e) {
      if (requestId !== refreshSeq.current) return;
      setError(toErrorMessage(e));
    } finally {
      if (requestId === refreshSeq.current) setIsLoading(false);
    }
  }

  useEffect(() => {
    const selected = initialScope();
    setCourseId(selected);
    void refresh(selected);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!courseId || courseId === ALL_TASKS) return;
    setError(null);
    try {
      await apiPost<Task>("/tasks", {
        course_id: courseId === PERSONAL_TASKS ? null : courseId,
        title,
        task_type: taskType,
      });
      setTitle("");
      await refresh();
    } catch (e) {
      setError(toErrorMessage(e));
    }
  }

  async function markDone(taskId: string) {
    setError(null);
    try {
      await apiPatch<Task>(`/tasks/${taskId}`, { status: "done" });
      await refresh();
    } catch (e) {
      setError(toErrorMessage(e));
    }
  }

  async function renameTask(task: Task) {
    const next = window.prompt("New task title", task.title);
    if (!next || !next.trim()) return;
    setError(null);
    try {
      await apiPatch<Task>(`/tasks/${task.id}`, { title: next.trim() });
      await refresh();
    } catch (e) {
      setError(toErrorMessage(e));
    }
  }

  async function deleteTask(taskId: string) {
    if (!window.confirm("Delete this task?")) return;
    setError(null);
    try {
      await apiDelete<{ ok: boolean }>(`/tasks/${taskId}`);
      await refresh();
    } catch (e) {
      setError(toErrorMessage(e));
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <h1 style={{ margin: 0 }}>Tasks</h1>

      <div className="card">
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <div style={{ fontWeight: 600 }}>Course</div>
          <select
            value={courseId}
            onChange={(e) => {
              const next = e.target.value;
              setCourseId(next);
              void refresh(next);
            }}
            style={{ padding: 8 }}
          >
            <option value={ALL_TASKS}>All tasks</option>
            <option value={PERSONAL_TASKS}>Personal tasks</option>
            {courses.map((c) => (
              <option key={c.id} value={c.id}>
                {c.code ? `${c.code} — ` : ""}{c.name}
              </option>
            ))}
          </select>
          <button type="button" onClick={() => void refresh()} style={{ padding: "8px 12px" }}>
            Refresh
          </button>
        </div>

        <div style={{ height: 12 }} />

        <div style={{ fontWeight: 600, marginBottom: 8 }}>Create task</div>
        <form onSubmit={onCreate} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Task title"
            style={{ padding: 8, minWidth: 260 }}
          />
          <select value={taskType} onChange={(e) => setTaskType(e.target.value)} style={{ padding: 8 }}>
            <option value="assignment">Assignment</option>
            <option value="exam">Exam</option>
            <option value="reading">Reading</option>
            <option value="project">Project</option>
            <option value="other">Other</option>
          </select>
          <button
            type="submit"
            style={{ padding: "8px 12px" }}
            disabled={!title || !courseId || courseId === ALL_TASKS}
          >
            Create
          </button>
        </form>
        {error ? <ErrorState message={error} onRetry={() => void refresh()} /> : null}
      </div>

      <div className="card">
        <div style={{ fontWeight: 600, marginBottom: 8 }}>Tasks</div>
        <div style={{ display: "grid", gap: 8 }}>
          {isLoading ? <LoadingState label="Loading tasks..." /> : null}
          {!isLoading && !error && tasks.length > 0 ? (
            <ContentState>
              {tasks.map((t) => (
                <div key={t.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <div style={{ fontWeight: 600 }}>{t.title}</div>
                    <div style={{ color: "#555", fontSize: 13 }}>
                      {(t.task_type || "task").toUpperCase()} • {t.status}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                    {t.status !== "done" && (
                      <button onClick={() => markDone(t.id)} style={{ padding: "6px 10px" }}>
                        Mark done
                      </button>
                    )}
                    <button onClick={() => renameTask(t)} style={{ padding: "6px 10px" }}>
                      Rename
                    </button>
                    <button onClick={() => deleteTask(t.id)} style={{ padding: "6px 10px" }}>
                      Delete
                    </button>
                    <div style={{ color: "#555", fontSize: 12 }}>{t.id}</div>
                  </div>
                </div>
              ))}
            </ContentState>
          ) : null}
          {!isLoading && !error && tasks.length === 0 ? (
            <EmptyState
              message={
                courseId === PERSONAL_TASKS
                  ? "No personal tasks yet."
                  : courseId === ALL_TASKS
                    ? "No tasks yet."
                    : "No tasks for this course yet."
              }
            />
          ) : null}
        </div>
      </div>
    </div>
  );
}

