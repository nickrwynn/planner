from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.learning import LearnerState
from app.models.study_flow import StudyFlowRun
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


def learning_demand(db: Session, *, user: User, mastery_aware: bool = False) -> dict[str, Any]:
    tasks = list(db.execute(select(Task).where(Task.user_id == user.id, Task.status != "done")).scalars())
    runs = list(
        db.execute(
            select(StudyFlowRun).where(StudyFlowRun.user_id == user.id, StudyFlowRun.status == "in_progress")
        ).scalars()
    )
    items: list[dict[str, Any]] = []
    for task in tasks:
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
        items.append(
            {
                "kind": "studyflow_run",
                "run_id": str(run.id),
                "title": f"StudyFlow {run.current_step_key}",
                "estimated_minutes": 45,
                "due_at": None,
                "exam": False,
                "stage": run.current_step_key,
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
