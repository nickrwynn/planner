from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class LearningEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "learning_events"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    learning_path_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("learning_paths.id", ondelete="SET NULL"), index=True, nullable=True
    )
    template_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("studyflow_templates.id", ondelete="SET NULL"), nullable=True
    )
    template_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    method_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    method_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stage_key: Mapped[str | None] = mapped_column(String(40), nullable=True)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    assistance_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    assessment_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    active_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    provenance: Mapped[str] = mapped_column(String(40), nullable=False, default="user")
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    concept_id: Mapped[UUID | None] = mapped_column(ForeignKey("kg_nodes.id", ondelete="SET NULL"), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(40), nullable=True)
    active_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
