"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "../../components/async-state";
import { apiGet, toErrorMessage } from "../../lib/api";
import type { Course } from "../../lib/types";

export default function LearningPathsPage() {
  const [courses, setCourses] = useState<Course[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void (async () => {
      try {
        setCourses(await apiGet<Course[]>("/courses"));
      } catch (e) {
        setError(toErrorMessage(e));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ margin: 0 }}>Learning Paths</h1>
        <p className="pageIntro">
          Academic courses are Learning Paths for now. Manual courses stay available without Canvas.
        </p>
      </div>
      {loading ? <LoadingState label="Loading learning paths..." /> : null}
      {error ? <ErrorState title="Learning Paths unavailable" message={error} /> : null}
      {!loading && !error && courses.length === 0 ? (
        <EmptyState message="No learning paths yet. Add a course to start organizing what you want to learn." />
      ) : null}
      {!loading && !error && courses.length > 0 ? (
        <div className="card" data-testid="content-state" style={{ display: "grid", gap: 8 }}>
          {courses.map((course) => (
            <Link key={course.id} href={`/courses/${course.id}`} style={{ fontWeight: 600 }}>
              {course.name}
            </Link>
          ))}
          <Link href="/courses" className="mutedLink">
            Manage courses
          </Link>
        </div>
      ) : null}
    </div>
  );
}
