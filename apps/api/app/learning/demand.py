from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.learning.retention import retention_estimate
from app.models.learning import KgNode, LearnerState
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
    "sample_problem": "application",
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
    "sample_problem": "sample_problem",
}


def _task_kind(task: Task) -> str:
    logistics = task.logistics_json or {}
    return str(logistics.get("kind") or "")


def _is_studyflow_task(task: Task) -> bool:
    logistics = task.logistics_json or {}
    return _task_kind(task) == "studyflow" or logistics.get("studyflow") is True


def _step_key_for_action(action: str) -> str | None:
    return ACTION_TO_STEP.get(action)


def _excerpt_unfinished(excerpt: dict) -> bool:
    steps = [step for step in (excerpt.get("steps") or []) if isinstance(step, dict)]
    if steps and all(str(step.get("status") or "") == "done" for step in steps):
        return False
    index = excerpt.get("cursor_step_index")
    # Finishing the last step sets the cursor to len(steps). That excerpt is done.
    if isinstance(index, int) and steps and index >= len(steps) and not any(
        str(step.get("status") or "") != "done" for step in steps
    ):
        return False
    return True


def _excerpt_step_key(excerpt: dict) -> str | None:
    if not _excerpt_unfinished(excerpt):
        return None
    steps = [step for step in (excerpt.get("steps") or []) if isinstance(step, dict)]
    index = excerpt.get("cursor_step_index")
    if isinstance(index, int) and 0 <= index < len(steps):
        current = steps[index]
        if str(current.get("status") or "") != "done":
            mapped = _step_key_for_action(str(current.get("action") or ""))
            if mapped:
                return mapped
    for step in steps:
        if str(step.get("status") or "") == "done":
            continue
        mapped = _step_key_for_action(str(step.get("action") or ""))
        if mapped:
            return mapped
    if steps:
        return "highlight_ask"
    return "read"


def _run_started(run: StudyFlowRun) -> bool:
    progress = run.progress_json or {}
    excerpts = progress.get("excerpts") if isinstance(progress.get("excerpts"), list) else []
    bookmark = progress.get("bookmark") if isinstance(progress.get("bookmark"), dict) else None
    return bool(run.resource_id or excerpts or bookmark)


def _unfinished_excerpt_ids(run: StudyFlowRun) -> set[str]:
    progress = run.progress_json or {}
    ids: set[str] = set()
    for item in progress.get("excerpts") or []:
        if isinstance(item, dict) and item.get("id") and _excerpt_unfinished(item):
            ids.add(str(item["id"]))
    return ids


def _live_step_key(run: StudyFlowRun) -> str | None:
    progress = run.progress_json or {}
    excerpts = [item for item in (progress.get("excerpts") or []) if isinstance(item, dict)]
    active_id = progress.get("active_excerpt_id")
    active = next((item for item in excerpts if item.get("id") == active_id), None)
    if isinstance(active, dict):
        key = _excerpt_step_key(active)
        if key:
            return key
    # Newest excerpts are stored first; scan every unfinished excerpt, not only later ones.
    for item in excerpts:
        nxt = _excerpt_step_key(item)
        if nxt:
            return nxt
    if excerpts:
        return None
    return run.current_step_key or "read"


def _studyflow_task_matches_run(task: Task, run: StudyFlowRun, flow: StudyFlow | None) -> bool:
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
        if not _run_started(run):
            continue
        flow = flows.get(run.flow_id)
        covering = [task for task in work_tasks if _studyflow_task_matches_run(task, run, flow)]
        if covering:
            excerpt_ids = {
                str((task.logistics_json or {}).get("excerpt_id"))
                for task in covering
                if (task.logistics_json or {}).get("excerpt_id")
            }
            whole_run = any(not (task.logistics_json or {}).get("excerpt_id") for task in covering)
            unfinished = _unfinished_excerpt_ids(run)
            if whole_run or (unfinished and unfinished <= excerpt_ids) or (not unfinished and excerpt_ids):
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
        nodes = {
            node.id: node
            for node in db.execute(select(KgNode).where(KgNode.user_id == user.id)).scalars()
        }
        for state in states:
            node = nodes.get(state.concept_id)
            live = retention_estimate(
                last_review_at=state.last_review_at,
                stability_hours=state.stability_hours,
                knowledge_kind=node.knowledge_kind if node else None,
            )
            retention = float(live["retention"])
            if retention < 0.85 or state.mastery < 0.7:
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
                        "retention": retention,
                    }
                )
            elif state.mastery >= 0.9 and retention >= 0.9:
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
