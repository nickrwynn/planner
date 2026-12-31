"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "../../components/async-state";
import { apiGet, toErrorMessage } from "../../lib/api";
import type { Course } from "../../lib/types";

export default function StudyPage() {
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
        <h1 style={{ margin: 0 }}>Study</h1>
        <p className="pageIntro">Continue a reading, open Study Lab, or start from a learning path.</p>
      </div>
      {loading ? <LoadingState label="Loading study..." /> : null}
      {error ? <ErrorState title="Study unavailable" message={error} /> : null}
      {!loading && !error ? (
        <div className="card" data-testid="content-state" style={{ display: "grid", gap: 10 }}>
          <Link href="/study-lab">Open Study Lab</Link>
          <Link href="/study/templates">Six-stage templates</Link>
          <Link href="/study/builder">StudyFlow builder</Link>
          {courses.length === 0 ? (
            <EmptyState message="Add a course, then open StudyFlows from that path." />
          ) : (
            courses.map((course) => (
              <Link key={course.id} href={`/courses/${course.id}/study-flows`}>
                StudyFlows · {course.name}
              </Link>
            ))
          )}
        </div>
      ) : null}
    </div>
  );
}
