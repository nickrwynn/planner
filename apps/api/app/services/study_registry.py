from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from datetime import UTC, datetime

from app.models.learning_event import LearningEvent
from app.models.learning_path import LearningPath
from app.models.study_execution import StudyFlowExecution
from app.models.study_method import StudyMethod
from app.models.study_template import StudyFlowTemplate, StudyFlowTemplateMethod, StudyFlowTemplateVersion
from app.models.user import User

STAGES = [
    ("orientation", "Orientation"),
    ("acquisition", "Acquisition"),
    ("comprehension", "Comprehension"),
    ("application", "Application"),
    ("consolidation", "Consolidation"),
    ("retention_transfer", "Retention and Transfer"),
]

SUBJECT_FAMILIES = [
    "general",
    "mathematics",
    "computer_science",
    "engineering",
    "science",
    "humanities",
    "languages",
    "professional",
    "certification",
    "creative",
    "physical",
    "exam_prep",
]

BUILTIN_METHODS = [
    {
        "method_id": "read_aloud",
        "display_name": "Read aloud",
        "description": "Read source material aloud.",
        "supported_stages_json": ["orientation", "acquisition"],
        "knowledge_types_json": ["declarative", "conceptual"],
        "config_schema_json": {"voice": "string"},
        "handler_key": "read_aloud",
        "assessment_strategy": "none",
        "estimated_minutes": 12,
        "requires_ai": False,
        "offline_capable": True,
    },
    {
        "method_id": "ask",
        "display_name": "Ask / comment",
        "description": "Ask a grounded question about the material.",
        "supported_stages_json": ["acquisition", "comprehension"],
        "knowledge_types_json": ["conceptual", "declarative"],
        "config_schema_json": {"grounding": "strict|hybrid|general"},
        "handler_key": "ask",
        "assessment_strategy": "none",
        "estimated_minutes": 8,
        "requires_ai": True,
        "offline_capable": False,
    },
    {
        "method_id": "sample_problem",
        "display_name": "Sample problem",
        "description": "Work a representative problem.",
        "supported_stages_json": ["application"],
        "knowledge_types_json": ["procedural", "conceptual"],
        "config_schema_json": {"assistance": "guided|independent"},
        "handler_key": "sample_problem",
        "assessment_strategy": "first_error",
        "estimated_minutes": 15,
        "requires_ai": True,
        "offline_capable": False,
    },
    {
        "method_id": "summarize",
        "display_name": "Summarize",
        "description": "Explain the material in your own words.",
        "supported_stages_json": ["comprehension", "consolidation"],
        "knowledge_types_json": ["conceptual"],
        "config_schema_json": {},
        "handler_key": "summarize",
        "assessment_strategy": "rubric",
        "estimated_minutes": 10,
        "requires_ai": False,
        "offline_capable": True,
    },
    {
        "method_id": "hide_recall",
        "display_name": "Hide, recall, summarize",
        "description": "Recall hidden material, then summarize.",
        "supported_stages_json": ["consolidation"],
        "knowledge_types_json": ["declarative", "conceptual"],
        "config_schema_json": {},
        "handler_key": "hide_recall",
        "assessment_strategy": "recall",
        "estimated_minutes": 10,
        "requires_ai": False,
        "offline_capable": True,
    },
    {
        "method_id": "flashcards",
        "display_name": "Flashcards",
        "description": "Retrieve key facts and relationships.",
        "supported_stages_json": ["consolidation", "retention_transfer"],
        "knowledge_types_json": ["declarative"],
        "config_schema_json": {"card_limit": "integer"},
        "handler_key": "flashcards",
        "assessment_strategy": "retrieval",
        "estimated_minutes": 10,
        "requires_ai": True,
        "offline_capable": True,
    },
    {
        "method_id": "quiz",
        "display_name": "Quiz",
        "description": "Assess understanding. Purpose depends on stage placement.",
        "supported_stages_json": [
            "orientation",
            "comprehension",
            "consolidation",
            "retention_transfer",
        ],
        "knowledge_types_json": ["declarative", "conceptual", "procedural"],
        "config_schema_json": {"question_count": "integer", "pass_threshold": "number"},
        "handler_key": "quiz",
        "assessment_strategy": "quiz",
        "estimated_minutes": 12,
        "requires_ai": True,
        "offline_capable": False,
    },
]


def ensure_registry(db: Session) -> None:
    for item in BUILTIN_METHODS:
        existing = (
            db.execute(
                select(StudyMethod).where(StudyMethod.method_id == item["method_id"], StudyMethod.version == 1)
            )
            .scalars()
            .first()
        )
        if existing:
            continue
        try:
            with db.begin_nested():
                db.add(StudyMethod(version=1, **item))
                db.flush()
        except IntegrityError:
            continue
    db.flush()
    for family in SUBJECT_FAMILIES:
        existing = (
            db.execute(
                select(StudyFlowTemplate).where(
                    StudyFlowTemplate.is_default.is_(True),
                    StudyFlowTemplate.subject_family == family,
                    StudyFlowTemplate.user_id.is_(None),
                )
            )
            .scalars()
            .first()
        )
        if existing:
            continue
        try:
            with db.begin_nested():
                template = StudyFlowTemplate(
                    user_id=None,
                    name=f"{family.replace('_', ' ').title()} default",
                    subject_family=family,
                    is_default=True,
                    current_version=1,
                )
                db.add(template)
                db.flush()
                version = StudyFlowTemplateVersion(
                    template_id=template.id,
                    version=1,
                    stages_json=[{"key": key, "label": label} for key, label in STAGES],
                )
                db.add(version)
                db.flush()
                placements = _default_placements(family)
                for stage_key, methods in placements.items():
                    for idx, method_id in enumerate(methods):
                        db.add(
                            StudyFlowTemplateMethod(
                                template_version_id=version.id,
                                method_id=method_id,
                                method_version=1,
                                stage_key=stage_key,
                                sort_order=idx,
                                enabled=True,
                                config_json={},
                            )
                        )
                db.flush()
        except IntegrityError:
            continue
    db.commit()


def _default_placements(family: str) -> dict[str, list[str]]:
    base = {
        "orientation": ["read_aloud", "quiz"],
        "acquisition": ["read_aloud", "ask"],
        "comprehension": ["summarize", "ask"],
        "application": ["sample_problem"],
        "consolidation": ["hide_recall", "flashcards", "quiz"],
        "retention_transfer": ["flashcards", "quiz"],
    }
    if family == "mathematics":
        base["application"] = ["sample_problem", "sample_problem"]
    if family == "physical":
        base["application"] = ["sample_problem"]
        base["retention_transfer"] = ["quiz"]
    return base


def list_methods(db: Session) -> list[StudyMethod]:
    ensure_registry(db)
    return list(db.execute(select(StudyMethod).order_by(StudyMethod.method_id, StudyMethod.version)).scalars().all())


def list_templates(db: Session, *, user: User) -> list[StudyFlowTemplate]:
    ensure_registry(db)
    return list(
        db.execute(
            select(StudyFlowTemplate)
            .where((StudyFlowTemplate.user_id.is_(None)) | (StudyFlowTemplate.user_id == user.id))
            .order_by(StudyFlowTemplate.updated_at.desc(), StudyFlowTemplate.created_at.desc())
        )
        .scalars()
        .all()
    )


def template_detail(db: Session, *, user: User, template_id: UUID) -> dict | None:
    ensure_registry(db)
    template = db.get(StudyFlowTemplate, template_id)
    if not template:
        return None
    if template.user_id not in (None, user.id):
        return None
    version = (
        db.execute(
            select(StudyFlowTemplateVersion).where(
                StudyFlowTemplateVersion.template_id == template.id,
                StudyFlowTemplateVersion.version == template.current_version,
            )
        )
        .scalars()
        .first()
    )
    methods = []
    if version:
        methods = list(
            db.execute(
                select(StudyFlowTemplateMethod)
                .where(StudyFlowTemplateMethod.template_version_id == version.id)
                .order_by(StudyFlowTemplateMethod.stage_key, StudyFlowTemplateMethod.sort_order)
            )
            .scalars()
            .all()
        )
    stages = []
    for key, label in STAGES:
        stages.append(
            {
                "key": key,
                "label": label,
                "methods": [
                    {
                        "id": str(m.id),
                        "method_id": m.method_id,
                        "method_version": m.method_version,
                        "sort_order": m.sort_order,
                        "enabled": m.enabled,
                        "config": m.config_json or {},
                    }
                    for m in methods
                    if m.stage_key == key
                ],
            }
        )
    return {
        "id": str(template.id),
        "name": template.name,
        "subject_family": template.subject_family,
        "is_default": template.is_default,
        "version": template.current_version,
        "stages": stages,
    }


def record_event(db: Session, *, user: User, payload: dict, provenance: str = "user") -> LearningEvent:
    learning_path_id = payload.get("learning_path_id")
    if learning_path_id is not None:
        path = db.get(LearningPath, learning_path_id)
        if path is None or path.user_id != user.id:
            raise ValueError("Learning path not found")
    template_id = payload.get("template_id")
    if template_id is not None:
        template = db.get(StudyFlowTemplate, template_id)
        if template is None or template.user_id not in (None, user.id):
            raise ValueError("Template not found")
    event = LearningEvent(
        user_id=user.id,
        learning_path_id=learning_path_id,
        template_id=template_id,
        template_version=payload.get("template_version"),
        method_id=payload.get("method_id"),
        method_version=payload.get("method_version"),
        stage_key=payload.get("stage_key"),
        event_type=payload["event_type"],
        assistance_level=payload.get("assistance_level"),
        assessment_json=payload.get("assessment"),
        active_duration_ms=payload.get("active_duration_ms"),
        evidence_json=payload.get("evidence"),
        provenance=provenance,
        score=payload.get("score"),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def save_template_version(
    db: Session,
    *,
    user: User,
    template_id: UUID,
    stages: list[dict],
    name: str | None = None,
) -> dict:
    template = (
        db.execute(select(StudyFlowTemplate).where(StudyFlowTemplate.id == template_id).with_for_update())
        .scalars()
        .first()
    )
    if not template or template.user_id not in (None, user.id):
        raise ValueError("Template not found")
    if template.user_id is None:
        owned = (
            db.execute(
                select(StudyFlowTemplate)
                .where(
                    StudyFlowTemplate.user_id == user.id,
                    StudyFlowTemplate.source_template_id == template.id,
                    StudyFlowTemplate.is_default.is_(False),
                )
                .order_by(StudyFlowTemplate.updated_at.desc())
                .with_for_update()
            )
            .scalars()
            .first()
        )
        if owned:
            template = owned
            next_version = template.current_version + 1
            template.current_version = next_version
            if name:
                template.name = name
            db.add(template)
        else:
            # Copy default into a user-owned template rather than mutating the shared default.
            template = StudyFlowTemplate(
                user_id=user.id,
                name=name or template.name,
                subject_family=template.subject_family,
                is_default=False,
                current_version=1,
                source_template_id=template.id,
            )
            db.add(template)
            db.flush()
            next_version = 1
    else:
        next_version = template.current_version + 1
        template.current_version = next_version
        if name:
            template.name = name
        db.add(template)
    version = StudyFlowTemplateVersion(
        template_id=template.id,
        version=next_version,
        stages_json=[{"key": key, "label": label} for key, label in STAGES],
    )
    db.add(version)
    db.flush()
    allowed = {key for key, _ in STAGES}
    for stage in stages:
        stage_key = stage.get("key")
        if stage_key not in allowed:
            raise ValueError(f"Invalid stage {stage_key}")
        for idx, method in enumerate(stage.get("methods") or []):
            db.add(
                StudyFlowTemplateMethod(
                    template_version_id=version.id,
                    method_id=method["method_id"],
                    method_version=int(method.get("method_version") or 1),
                    stage_key=stage_key,
                    sort_order=idx,
                    enabled=bool(method.get("enabled", True)),
                    config_json=method.get("config") or {},
                )
            )
    db.commit()
    detail = template_detail(db, user=user, template_id=template.id)
    if not detail:
        raise ValueError("Template not found")
    return detail


def restore_template_version(db: Session, *, user: User, template_id: UUID, version: int) -> dict:
    template = db.get(StudyFlowTemplate, template_id)
    if not template or template.user_id != user.id:
        raise ValueError("Template not found")
    old = (
        db.execute(
            select(StudyFlowTemplateVersion).where(
                StudyFlowTemplateVersion.template_id == template.id,
                StudyFlowTemplateVersion.version == version,
            )
        )
        .scalars()
        .first()
    )
    if not old:
        raise ValueError("Version not found")
    detail = template_detail(db, user=user, template_id=template.id)
    # Rebuild stages from the requested version's methods.
    methods = list(
        db.execute(
            select(StudyFlowTemplateMethod)
            .where(StudyFlowTemplateMethod.template_version_id == old.id)
            .order_by(StudyFlowTemplateMethod.stage_key, StudyFlowTemplateMethod.sort_order)
        )
        .scalars()
        .all()
    )
    stages = []
    for key, _label in STAGES:
        stages.append(
            {
                "key": key,
                "methods": [
                    {
                        "method_id": m.method_id,
                        "method_version": m.method_version,
                        "enabled": m.enabled,
                        "config": m.config_json or {},
                    }
                    for m in methods
                    if m.stage_key == key
                ],
            }
        )
    _ = detail
    return save_template_version(db, user=user, template_id=template.id, stages=stages)


def start_execution(
    db: Session,
    *,
    user: User,
    template_id: UUID,
    learning_path_id: UUID | None = None,
    control_mode: str = "manual",
) -> StudyFlowExecution:
    template = db.get(StudyFlowTemplate, template_id)
    if not template or template.user_id not in (None, user.id):
        raise ValueError("Template not found")
    if learning_path_id is not None:
        path = db.get(LearningPath, learning_path_id)
        if path is None or path.user_id != user.id:
            raise ValueError("Learning path not found")
    run = StudyFlowExecution(
        user_id=user.id,
        learning_path_id=learning_path_id,
        template_id=template.id,
        template_version=template.current_version,
        status="in_progress",
        control_mode=control_mode if control_mode in {"manual", "ai_assisted", "adaptive"} else "manual",
        current_stage_key="orientation",
        current_method_index=0,
        stage_states_json={key: "pending" for key, _ in STAGES},
        started_at=datetime.now(UTC),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def skip_stage(db: Session, *, user: User, execution_id: UUID, stage_key: str) -> StudyFlowExecution:
    run = (
        db.execute(select(StudyFlowExecution).where(StudyFlowExecution.id == execution_id).with_for_update())
        .scalars()
        .first()
    )
    if not run or run.user_id != user.id:
        raise ValueError("Execution not found")
    allowed = {key for key, _ in STAGES}
    if stage_key not in allowed:
        raise ValueError(f"Invalid stage {stage_key}")
    states = dict(run.stage_states_json or {})
    states[stage_key] = "skipped"
    run.stage_states_json = states
    if run.current_stage_key == stage_key:
        keys = [key for key, _ in STAGES]
        next_key = None
        for key in keys[keys.index(stage_key) + 1 :]:
            if states.get(key) not in {"skipped", "completed"}:
                next_key = key
                break
        if next_key:
            run.current_stage_key = next_key
            run.current_method_index = 0
    if all((states.get(key) in {"skipped", "completed"}) for key, _ in STAGES):
        run.status = "completed"
        run.completed_at = datetime.now(UTC)
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def apply_gate_failure(*, policy: str | None = None) -> dict:
    chosen = policy or "targeted_remediation"
    if chosen == "restart_sequence":
        return {"policy": chosen, "action": "restart_sequence"}
    return {"policy": "targeted_remediation", "action": "repeat_method_or_prerequisite"}


LEGACY_ACTION_MAP = {
    "read_aloud": "read_aloud",
    "comment": "ask",
    "ask_cursor": "ask",
    "sample_problem": "sample_problem",
    "summarize": "summarize",
    "hide_recall_summarize": "hide_recall",
    "flashcards": "flashcards",
    "quiz": "quiz",
}


def import_legacy_template(db: Session, *, user: User, steps: list[dict], name: str = "Imported template") -> dict:
    ensure_registry(db)
    stages = {key: [] for key, _ in STAGES}
    for step in steps:
        action = str(step.get("action") or "")
        if not action:
            continue
        method_id = LEGACY_ACTION_MAP.get(action, action)
        stage = "consolidation" if method_id in {"quiz", "flashcards", "hide_recall"} else "acquisition"
        if method_id == "sample_problem":
            stage = "application"
        if method_id == "summarize":
            stage = "comprehension"
        stages[stage].append(
            {
                "method_id": method_id,
                "method_version": 1,
                "enabled": True,
                "config": {"legacy_action": action, "on_fail": step.get("on_fail"), "gate": step.get("gate")},
            }
        )
    template = StudyFlowTemplate(
        user_id=user.id,
        name=name,
        subject_family="general",
        is_default=False,
        current_version=0,
    )
    db.add(template)
    db.flush()
    return save_template_version(
        db,
        user=user,
        template_id=template.id,
        stages=[{"key": key, "methods": stages[key]} for key, _ in STAGES],
        name=name,
    )


def propose_template_from_nl(message: str) -> dict:
    text = (message or "").lower()
    stages = []
    for key, label in STAGES:
        methods = []
        if key == "orientation":
            methods = [{"method_id": "read_aloud"}]
        elif key == "acquisition":
            methods = [{"method_id": "ask"}]
        elif key == "comprehension":
            methods = [{"method_id": "summarize"}]
        elif key == "application":
            methods = [{"method_id": "sample_problem"}]
        elif key == "consolidation":
            methods = [{"method_id": "quiz"}]
        elif key == "retention_transfer":
            methods = [{"method_id": "flashcards"}]
        if "visual" in text and key == "acquisition":
            methods.append({"method_id": "read_aloud"})
        stages.append({"key": key, "label": label, "methods": methods})
    return {
        "saved": False,
        "requires_approval": True,
        "stages": stages,
        "assumptions": ["This is a proposal. Inspect and edit before adopting."],
    }

