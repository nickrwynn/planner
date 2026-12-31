from __future__ import annotations

from sqlalchemy import JSON, Boolean, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class StudyMethod(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "study_methods"
    __table_args__ = (UniqueConstraint("method_id", "version", name="uq_study_methods_id_version"),)

    method_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    supported_stages_json: Mapped[list] = mapped_column(JSON, nullable=False)
    knowledge_types_json: Mapped[list] = mapped_column(JSON, nullable=False)
    config_schema_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    handler_key: Mapped[str] = mapped_column(String(80), nullable=False)
    assessment_strategy: Mapped[str] = mapped_column(String(80), nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    requires_ai: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    offline_capable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
