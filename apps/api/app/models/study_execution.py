from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class StudyFlowExecution(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "studyflow_executions"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    learning_path_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("learning_paths.id", ondelete="SET NULL"), index=True, nullable=True
    )
    template_id: Mapped[UUID] = mapped_column(ForeignKey("studyflow_templates.id", ondelete="CASCADE"), index=True)
    template_version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="in_progress")
    control_mode: Mapped[str] = mapped_column(String(30), nullable=False, default="manual")
    current_stage_key: Mapped[str] = mapped_column(String(40), nullable=False, default="orientation")
    current_method_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stage_states_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
