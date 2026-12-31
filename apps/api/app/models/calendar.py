from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class CalendarState(Base, TimestampMixin):
    """Per-user calendar clock used for optimistic concurrency."""

    __tablename__ = "calendar_states"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    calendar_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    min_sleep_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=480)
    sleep_start_local: Mapped[str] = mapped_column(String(5), nullable=False, default="23:00")
    preferences_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    user = relationship("User")


class CalendarBlock(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Events, commitments, availability, sleep, and work sessions."""

    __tablename__ = "calendar_blocks"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('event','fixed_commitment','flexible_commitment','work_session',"
            "'availability','sleep','travel','recovery')",
            name="ck_calendar_blocks_kind",
        ),
        CheckConstraint("end_at > start_at", name="ck_calendar_blocks_range"),
        UniqueConstraint(
            "user_id",
            "external_calendar_id",
            "external_event_id",
            name="uq_calendar_blocks_external",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"), index=True, nullable=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    splittable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    min_session_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_session_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    travel_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    setup_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    recovery_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    remaining_effort_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cognitive_load: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    recurrence_rule: Mapped[str | None] = mapped_column(String(200), nullable=True)
    external_calendar_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    external_event_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="native")

    user = relationship("User")
    task = relationship("Task")


class TaskDependency(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "task_dependencies"
    __table_args__ = (
        UniqueConstraint("user_id", "predecessor_task_id", "successor_task_id", name="uq_task_dependencies_edge"),
        CheckConstraint("predecessor_task_id <> successor_task_id", name="ck_task_dependencies_distinct"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    predecessor_task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    successor_task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)


class ScheduleProposal(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "schedule_proposals"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','approved','rejected','stale')",
            name="ck_schedule_proposals_status",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    calendar_version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    profile: Mapped[str] = mapped_column(String(40), nullable=False, default="balanced")
    scope: Mapped[str] = mapped_column(String(40), nullable=False, default="everything")
    solver_status: Mapped[str] = mapped_column(String(20), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    validation_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    explanation_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ScheduleSnapshot(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "schedule_snapshots"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    calendar_version: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(80), nullable=False)
    snapshot_json: Mapped[dict] = mapped_column(JSON, nullable=False)


class CalendarAuditEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "calendar_audit_events"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    calendar_version: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    detail_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
