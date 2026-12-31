from __future__ import annotations

from uuid import UUID

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class StudyFlowTemplate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "studyflow_templates"
    __table_args__ = (
        Index(
            "uq_studyflow_default_family",
            "subject_family",
            unique=True,
            sqlite_where=text("is_default = 1 AND user_id IS NULL"),
            postgresql_where=text("is_default IS TRUE AND user_id IS NULL"),
        ),
    )

    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True)
    learning_path_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("learning_paths.id", ondelete="SET NULL"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_family: Mapped[str] = mapped_column(String(60), nullable=False, default="general")
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_template_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("studyflow_templates.id", ondelete="SET NULL"), index=True, nullable=True
    )


class StudyFlowTemplateVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "studyflow_template_versions"
    __table_args__ = (UniqueConstraint("template_id", "version", name="uq_studyflow_template_versions"),)

    template_id: Mapped[UUID] = mapped_column(ForeignKey("studyflow_templates.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    stages_json: Mapped[list] = mapped_column(JSON, nullable=False)


class StudyFlowTemplateMethod(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "studyflow_template_methods"

    template_version_id: Mapped[UUID] = mapped_column(
        ForeignKey("studyflow_template_versions.id", ondelete="CASCADE"), index=True
    )
    method_id: Mapped[str] = mapped_column(String(80), nullable=False)
    method_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    stage_key: Mapped[str] = mapped_column(String(40), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
