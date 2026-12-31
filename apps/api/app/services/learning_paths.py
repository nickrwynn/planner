from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.course import Course
from app.models.learning_path import LearningPath
from app.models.notebook import Notebook
from app.models.resource import Resource
from app.models.study_flow import StudyFlow
from app.models.user import User
from app.schemas.course import CourseUpdate
from app.schemas.learning_path import LearningPathCreate, LearningPathRead, LearningPathUpdate


def to_read(path: LearningPath) -> LearningPathRead:
    return LearningPathRead(
        id=path.id,
        user_id=path.user_id,
        title=path.title,
        description=path.description,
        kind=path.kind,
        status=path.status,
        source=path.source,
        source_type=path.source_type,
        source_ref=path.source_ref,
        source_institution=path.source_institution,
        legacy_course_id=path.legacy_course_id,
        code=path.code,
        term=path.term,
        color=path.color,
        objectives=path.objectives_json,
        target_competence=path.target_competence,
        prior_knowledge=path.prior_knowledge,
        prerequisites=path.prerequisites_json,
        curriculum=path.curriculum_json,
        weekly_minutes_budget=path.weekly_minutes_budget,
        target_completion_date=path.target_completion_date,
        estimated_effort_hours=path.estimated_effort_hours,
        created_at=path.created_at,
        updated_at=path.updated_at,
    )


def list_paths(db: Session, *, user: User, include_archived: bool = False) -> list[LearningPath]:
    stmt = select(LearningPath).where(LearningPath.user_id == user.id)
    if not include_archived:
        stmt = stmt.where(LearningPath.status != "archived")
    return list(db.execute(stmt.order_by(LearningPath.created_at.desc())).scalars().all())


def get_path(db: Session, *, user: User, path_id: UUID) -> LearningPath | None:
    return (
        db.execute(select(LearningPath).where(LearningPath.user_id == user.id, LearningPath.id == path_id))
        .scalars()
        .first()
    )


def _institution_for_course(course: Course) -> str | None:
    if (course.source_type or "") == "canvas":
        return (get_settings().canvas_default_base_url or "").strip() or None
    return None


def ensure_path_for_course(db: Session, *, course: Course) -> LearningPath:
    existing = (
        db.execute(select(LearningPath).where(LearningPath.legacy_course_id == course.id))
        .scalars()
        .first()
    )
    institution = _institution_for_course(course)
    source = "canvas" if (course.source_type or "") == "canvas" else "manual"
    if existing:
        existing.title = course.name
        existing.code = course.code
        existing.term = course.term
        existing.color = course.color
        existing.source = source
        existing.source_type = course.source_type
        existing.source_ref = course.source_ref
        existing.source_institution = institution
        existing.kind = "academic_course"
        if existing.status == "archived":
            existing.status = "active"
        db.add(existing)
        _associate_course_children(db, course=course, path=existing)
        return existing

    path = LearningPath(
        user_id=course.user_id,
        title=course.name,
        kind="academic_course",
        status="active",
        source=source,
        source_type=course.source_type,
        source_ref=course.source_ref,
        source_institution=institution,
        legacy_course_id=course.id,
        code=course.code,
        term=course.term,
        color=course.color,
    )
    db.add(path)
    db.flush()
    _associate_course_children(db, course=course, path=path)
    return path


def _associate_course_children(db: Session, *, course: Course, path: LearningPath) -> None:
    for resource in db.execute(select(Resource).where(Resource.course_id == course.id)).scalars():
        if resource.user_id != course.user_id:
            continue
        resource.learning_path_id = path.id
        db.add(resource)
    for notebook in db.execute(select(Notebook).where(Notebook.course_id == course.id)).scalars():
        if notebook.user_id != course.user_id:
            continue
        notebook.learning_path_id = path.id
        db.add(notebook)
    for flow in db.execute(select(StudyFlow).where(StudyFlow.course_id == course.id)).scalars():
        if flow.user_id != course.user_id:
            continue
        flow.learning_path_id = path.id
        db.add(flow)


def backfill_paths_for_user(db: Session, *, user: User) -> int:
    created = 0
    courses = db.execute(select(Course).where(Course.user_id == user.id)).scalars().all()
    for course in courses:
        before = (
            db.execute(select(LearningPath.id).where(LearningPath.legacy_course_id == course.id))
            .scalars()
            .first()
        )
        ensure_path_for_course(db, course=course)
        if before is None:
            created += 1
    db.commit()
    return created


def create_path(db: Session, *, user: User, data: LearningPathCreate) -> LearningPath:
    path = LearningPath(
        user_id=user.id,
        title=data.title.strip(),
        description=data.description,
        kind=data.kind or "general",
        status="active",
        source="manual",
        objectives_json=data.objectives,
        target_competence=data.target_competence,
        prior_knowledge=data.prior_knowledge,
        prerequisites_json=data.prerequisites,
        curriculum_json=data.curriculum,
        weekly_minutes_budget=data.weekly_minutes_budget,
        target_completion_date=data.target_completion_date,
        estimated_effort_hours=data.estimated_effort_hours,
    )
    db.add(path)
    db.commit()
    db.refresh(path)
    return path


def update_path(db: Session, *, path: LearningPath, data: LearningPathUpdate) -> LearningPath:
    patch = data.model_dump(exclude_unset=True)
    mapping = {
        "objectives": "objectives_json",
        "prerequisites": "prerequisites_json",
        "curriculum": "curriculum_json",
    }
    for key, value in patch.items():
        setattr(path, mapping.get(key, key), value)
    db.add(path)

    if path.legacy_course_id and path.kind == "academic_course":
        course = db.get(Course, path.legacy_course_id)
        if course and course.user_id == path.user_id:
            if "title" in patch:
                course.name = path.title
            if "code" in patch:
                course.code = path.code
            if "term" in patch:
                course.term = path.term
            if "color" in patch:
                course.color = path.color
            db.add(course)
    db.commit()
    db.refresh(path)
    return path


def archive_path_for_deleted_course(db: Session, *, course: Course) -> None:
    path = (
        db.execute(select(LearningPath).where(LearningPath.legacy_course_id == course.id))
        .scalars()
        .first()
    )
    if not path:
        return
    path.status = "archived"
    path.legacy_course_id = None
    db.add(path)


def sync_course_update(db: Session, *, course: Course, data: CourseUpdate) -> None:
    _ = data
    ensure_path_for_course(db, course=course)
