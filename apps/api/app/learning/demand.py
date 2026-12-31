from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.learning import LearnerState
from app.models.study_flow import StudyFlow, StudyFlowRun
from app.models.task import Task
from app.models.user import User


STAGES = [
    "orientation",
    "acquisition",
    "comprehension",
    "application",
    "consolidation",
    "retention_transfer",
]

# Planner rows stored as tasks that are not schedulable learning work.
NON_WORK_KINDS = {"event", "note", "focus"}

# Current StudyFlow runs use excerpt-step keys; map them onto the six declared stages.
STEP_TO_STAGE = {
    "read": "acquisition",
    "highlight_ask": "comprehension",
    "summarize": "consolidation",
    "review": "retention_transfer",
}


ACTION_TO_STEP = {
    "comment": "highlight_ask",
    "ask_cursor": "highlight_ask",
    "read_aloud": "read",
    "summarize": "summarize",
    "hide_recall_summarize": "summarize",
    "flashcards": "review",
    "quiz": "review",
    "sample_problem": "review",
}


def _task_kind(task: Task) -> str:
    logistics = task.logistics_json or {}
    return str(logistics.get("kind") or "")


def _is_studyflow_task(task: Task) -> bool:
    logistics = task.logistics_json or {}
    return _task_kind(task) == "studyflow" or logistics.get("studyflow") is True


def _excerpt_step_key(excerpt: dict) -> str | None:
    steps = excerpt.get("steps") or []
    index = excerpt.get("cursor_step_index")
    # Finishing the last step sets the cursor to len(steps). That excerpt is done.
    if isinstance(index, int) and steps and index >= len(steps):
        return None
    if isinstance(index, int) and 0 <= index < len(steps) and isinstance(steps[index], dict):
        action = str(steps[index].get("action") or "")
        mapped = ACTION_TO_STEP.get(action)
        if mapped:
            return mapped
    if steps:
        return "highlight_ask"
    return "read"


def _live_step_key(run: StudyFlowRun) -> str | None:
    progress = run.progress_json or {}
    excerpts = [item for item in (progress.get("excerpts") or []) if isinstance(item, dict)]
    active_id = progress.get("active_excerpt_id")
    active = next((item for item in excerpts if item.get("id") == active_id), None)
    if active is None and excerpts:
        active = excerpts[-1]
    if isinstance(active, dict):
        key = _excerpt_step_key(active)
        if key:
            return key
        start = excerpts.index(active) + 1 if active in excerpts else 0
        for item in excerpts[start:]:
            nxt = _excerpt_step_key(item)
            if nxt:
                return nxt
        return None
    return run.current_step_key or "read"


def _studyflow_task_covers_run(task: Task, run: StudyFlowRun, flow: StudyFlow | None) -> bool:
    if not _is_studyflow_task(task):
        return False
    logistics = task.logistics_json or {}
    resource_id = logistics.get("resource_id")
    course_id = logistics.get("course_id")
    if run.resource_id and resource_id and str(resource_id) == str(run.resource_id):
        return True
    if flow and course_id and str(course_id) == str(flow.course_id):
        if not resource_id or not run.resource_id or str(resource_id) == str(run.resource_id):
            return True
    return False


def learning_demand(db: Session, *, user: User, mastery_aware: bool = False) -> dict[str, Any]:
    tasks = list(db.execute(select(Task).where(Task.user_id == user.id, Task.status != "done")).scalars())
    runs = list(
        db.execute(
            select(StudyFlowRun).where(StudyFlowRun.user_id == user.id, StudyFlowRun.status == "in_progress")
        ).scalars()
    )
    flows = {
        flow.id: flow
        for flow in db.execute(select(StudyFlow).where(StudyFlow.user_id == user.id)).scalars()
    }
    items: list[dict[str, Any]] = []
    work_tasks: list[Task] = []
    for task in tasks:
        if _task_kind(task) in NON_WORK_KINDS:
            continue
        work_tasks.append(task)
        minutes = task.estimated_minutes if task.estimated_minutes is not None else 60
        items.append(
            {
                "kind": "task",
                "task_id": str(task.id),
                "title": task.title,
                "estimated_minutes": minutes,
                "due_at": task.due_at.isoformat() if task.due_at else None,
                "exam": task.task_type == "exam",
                "stage": None,
            }
        )
    for run in runs:
        flow = flows.get(run.flow_id)
        if any(_studyflow_task_covers_run(task, run, flow) for task in work_tasks):
            continue
        step_key = _live_step_key(run)
        if not step_key:
            continue
        items.append(
            {
                "kind": "studyflow_run",
                "run_id": str(run.id),
                "title": f"StudyFlow {step_key}",
                "estimated_minutes": 45,
                "due_at": None,
                "exam": False,
                "stage": STEP_TO_STAGE.get(step_key, "orientation"),
                "step_key": step_key,
                "stages_need_not_share_one_sitting": True,
            }
        )
    if mastery_aware:
        states = list(db.execute(select(LearnerState).where(LearnerState.user_id == user.id)).scalars())
        for state in states:
            if state.retention < 0.85 or state.mastery < 0.7:
                extra = 30 if state.mastery < 0.7 else 20
                items.append(
                    {
                        "kind": "review",
                        "concept_id": str(state.concept_id),
                        "title": "Review session",
                        "estimated_minutes": extra,
                        "due_at": None,
                        "exam": False,
                        "stage": "retention_transfer",
                        "reason": "low mastery or retention",
                        "mastery": state.mastery,
                        "retention": state.retention,
                    }
                )
            elif state.mastery >= 0.9 and state.retention >= 0.9:
                items.append(
                    {
                        "kind": "release_time",
                        "concept_id": str(state.concept_id),
                        "title": "Release unnecessary scheduled time",
                        "estimated_minutes": 0,
                        "proposal_only": True,
                    }
                )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mastery_aware": mastery_aware,
        "calendar_writes_mastery": False,
        "user_must_approve_calendar_changes": True,
        "items": items,
        "stages": STAGES,
    }
