"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "../../components/async-state";
import { apiGet, apiPost, toErrorMessage } from "../../lib/api";
import type { LearningPath } from "../../lib/types";

type PathDraft = LearningPath & { assumptions?: string[]; saved?: boolean };

function splitLines(value: string): string[] {
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

export default function LearningPathsPage() {
  const [paths, setPaths] = useState<LearningPath[]>([]);
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState("general");
  const [draftTitle, setDraftTitle] = useState("");
  const [draftKind, setDraftKind] = useState("general");
  const [nl, setNl] = useState("");
  const [draft, setDraft] = useState<PathDraft | null>(null);
  const [priorKnowledge, setPriorKnowledge] = useState("");
  const [prerequisites, setPrerequisites] = useState("");
  const [curriculum, setCurriculum] = useState("");
  const [weeklyMinutes, setWeeklyMinutes] = useState("");
  const [effortHours, setEffortHours] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [savingDraft, setSavingDraft] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const draftRequest = useRef(0);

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

  async function onDraft(e: React.FormEvent) {
    e.preventDefault();
    if (!nl.trim() || drafting || savingDraft) return;
    const requestId = draftRequest.current + 1;
    draftRequest.current = requestId;
    setDrafting(true);
    try {
      const next = await apiPost<PathDraft>("/learning-paths/draft-from-nl", { message: nl.trim() });
      if (requestId !== draftRequest.current) return;
      setDraft(next);
      setDraftTitle(next.title);
      setDraftKind(next.kind || "general");
      setPriorKnowledge(next.prior_knowledge || "");
      setPrerequisites((next.prerequisites || []).join("\n"));
      setCurriculum((next.curriculum || []).join("\n"));
      setWeeklyMinutes(next.weekly_minutes_budget != null ? String(next.weekly_minutes_budget) : "");
      setEffortHours(next.estimated_effort_hours != null ? String(next.estimated_effort_hours) : "");
      setError(null);
    } catch (err) {
      if (requestId !== draftRequest.current) return;
      setError(toErrorMessage(err));
    } finally {
      if (requestId === draftRequest.current) setDrafting(false);
    }
  }

  function optionalNumber(value: string, label: string): number | null {
    const trimmed = value.trim();
    if (!trimmed) return null;
    const parsed = Number(trimmed);
    if (!Number.isFinite(parsed)) {
      throw new Error(`${label} must be a finite number`);
    }
    if (label === "Weekly minutes budget" && (parsed < 0 || parsed > 10080)) {
      throw new Error("Weekly minutes budget must be between 0 and 10080");
    }
    return parsed;
  }

  async function onSaveDraft() {
    if (!draft || savingDraft || drafting) return;
    const requestId = draftRequest.current;
    setSavingDraft(true);
    try {
      await apiPost("/learning-paths", {
        title: draftTitle.trim() || draft.title,
        description: draft.description,
        kind: draftKind,
        objectives: draft.objectives,
        prior_knowledge: priorKnowledge.trim() || null,
        prerequisites: splitLines(prerequisites),
        curriculum: splitLines(curriculum),
        weekly_minutes_budget: optionalNumber(weeklyMinutes, "Weekly minutes budget"),
        estimated_effort_hours: optionalNumber(effortHours, "Estimated effort hours"),
      });
      if (requestId !== draftRequest.current) {
        await refresh();
        return;
      }
      setDraft(null);
      setNl("");
      setPriorKnowledge("");
      setPrerequisites("");
      setCurriculum("");
      setWeeklyMinutes("");
      setEffortHours("");
      await refresh();
    } catch (err) {
      setError(toErrorMessage(err));
    } finally {
      setSavingDraft(false);
    }
  }

  return (
    <main style={{ padding: 24, maxWidth: 880 }}>
      <h1>Learning Paths</h1>
      <p>Organize academic courses and nonacademic skills. Canvas is optional.</p>
      <form onSubmit={onDraft} style={{ display: "grid", gap: 8, marginBottom: 16 }}>
        <textarea
          value={nl}
          onChange={(e) => setNl(e.target.value)}
          placeholder="I want to learn FPGA development. I already know C++ and computer architecture, but I have limited digital logic experience. I can dedicate 6 hours per week."
          aria-label="Describe what you want to learn"
          rows={3}
        />
        <button type="submit" disabled={drafting || savingDraft}>
          {drafting ? "Proposing…" : "Propose path from description"}
        </button>
      </form>
      {draft ? (
        <section style={{ border: "1px solid #d1d5db", padding: 12, marginBottom: 16, display: "grid", gap: 8 }}>
          <h2>Draft path — inspect before saving</h2>
          <p>{draft.description}</p>
          <ul>
            {(draft.assumptions || []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <label>
            Title
            <input
              value={draftTitle}
              onChange={(e) => setDraftTitle(e.target.value)}
              aria-label="Draft title"
              style={{ display: "block", width: "100%" }}
            />
          </label>
          <label>
            Kind
            <select
              value={draftKind}
              onChange={(e) => setDraftKind(e.target.value)}
              aria-label="Draft kind"
              style={{ display: "block" }}
            >
              <option value="general">General</option>
              <option value="academic_course">Academic course</option>
              <option value="creative">Creative</option>
              <option value="language">Language</option>
              <option value="physical">Physical skill</option>
              <option value="certification">Certification</option>
            </select>
          </label>
          <label>
            Prior knowledge
            <textarea
              value={priorKnowledge}
              onChange={(e) => setPriorKnowledge(e.target.value)}
              aria-label="Prior knowledge"
              rows={2}
              style={{ display: "block", width: "100%" }}
            />
          </label>
          <label>
            Prerequisites
            <textarea
              value={prerequisites}
              onChange={(e) => setPrerequisites(e.target.value)}
              aria-label="Prerequisites"
              rows={3}
              style={{ display: "block", width: "100%" }}
            />
          </label>
          <label>
            Curriculum
            <textarea
              value={curriculum}
              onChange={(e) => setCurriculum(e.target.value)}
              aria-label="Curriculum"
              rows={4}
              style={{ display: "block", width: "100%" }}
            />
          </label>
          <label>
            Weekly minutes budget
            <input
              value={weeklyMinutes}
              onChange={(e) => setWeeklyMinutes(e.target.value)}
              aria-label="Weekly minutes budget"
              inputMode="numeric"
              style={{ display: "block" }}
            />
          </label>
          <label>
            Estimated effort hours
            <input
              value={effortHours}
              onChange={(e) => setEffortHours(e.target.value)}
              aria-label="Estimated effort hours"
              inputMode="decimal"
              style={{ display: "block" }}
            />
          </label>
          <button type="button" onClick={() => void onSaveDraft()} disabled={savingDraft || drafting}>
            {savingDraft ? "Saving…" : "Save draft"}
          </button>
        </section>
      ) : null}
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
          <option value="certification">Certification</option>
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
