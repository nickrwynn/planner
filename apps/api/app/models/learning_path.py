from __future__ import annotations

from uuid import UUID

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class LearningPath(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "learning_paths"
    __table_args__ = (
        UniqueConstraint("legacy_course_id", name="uq_learning_paths_legacy_course_id"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False, default="general")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="manual")
    source_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_institution: Mapped[str | None] = mapped_column(String(300), nullable=True)
    legacy_course_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    term: Mapped[str | None] = mapped_column(String(50), nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    objectives_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    target_competence: Mapped[str | None] = mapped_column(Text, nullable=True)
    prior_knowledge: Mapped[str | None] = mapped_column(Text, nullable=True)
    prerequisites_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    curriculum_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    weekly_minutes_budget: Mapped[int | None] = mapped_column(Integer, nullable=True)
    target_completion_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    estimated_effort_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
