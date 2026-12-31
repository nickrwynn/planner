"""Method registry, six-stage templates, and M2 learning events.

Revision ID: 0030
Revises: 0029
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0030"
down_revision = "0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "study_methods",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("method_id", sa.String(length=80), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("supported_stages_json", sa.JSON(), nullable=False),
        sa.Column("knowledge_types_json", sa.JSON(), nullable=False),
        sa.Column("config_schema_json", sa.JSON(), nullable=False),
        sa.Column("handler_key", sa.String(length=80), nullable=False),
        sa.Column("assessment_strategy", sa.String(length=80), nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False),
        sa.Column("requires_ai", sa.Boolean(), nullable=False),
        sa.Column("offline_capable", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("method_id", "version", name="uq_study_methods_id_version"),
    )
    op.create_index("ix_study_methods_method_id", "study_methods", ["method_id"])

    op.create_table(
        "studyflow_templates",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("learning_path_id", sa.Uuid(as_uuid=True), sa.ForeignKey("learning_paths.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("subject_family", sa.String(length=60), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("current_version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_studyflow_templates_user_id", "studyflow_templates", ["user_id"])
    op.create_index("ix_studyflow_templates_learning_path_id", "studyflow_templates", ["learning_path_id"])
    op.create_index(
        "uq_studyflow_default_family",
        "studyflow_templates",
        ["subject_family"],
        unique=True,
        postgresql_where=sa.text("is_default IS TRUE AND user_id IS NULL"),
        sqlite_where=sa.text("is_default = 1 AND user_id IS NULL"),
    )

    op.create_table(
        "studyflow_template_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("template_id", sa.Uuid(as_uuid=True), sa.ForeignKey("studyflow_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("stages_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("template_id", "version", name="uq_studyflow_template_versions"),
    )
    op.create_index("ix_studyflow_template_versions_template_id", "studyflow_template_versions", ["template_id"])

    op.create_table(
        "studyflow_template_methods",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("template_version_id", sa.Uuid(as_uuid=True), sa.ForeignKey("studyflow_template_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("method_id", sa.String(length=80), nullable=False),
        sa.Column("method_version", sa.Integer(), nullable=False),
        sa.Column("stage_key", sa.String(length=40), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("config_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_studyflow_template_methods_template_version_id", "studyflow_template_methods", ["template_version_id"])

    op.create_table(
        "learning_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("learning_path_id", sa.Uuid(as_uuid=True), sa.ForeignKey("learning_paths.id", ondelete="SET NULL"), nullable=True),
        sa.Column("template_id", sa.Uuid(as_uuid=True), sa.ForeignKey("studyflow_templates.id", ondelete="SET NULL"), nullable=True),
        sa.Column("template_version", sa.Integer(), nullable=True),
        sa.Column("method_id", sa.String(length=80), nullable=True),
        sa.Column("method_version", sa.Integer(), nullable=True),
        sa.Column("stage_key", sa.String(length=40), nullable=True),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("assistance_level", sa.String(length=40), nullable=True),
        sa.Column("assessment_json", sa.JSON(), nullable=True),
        sa.Column("active_duration_ms", sa.Integer(), nullable=True),
        sa.Column("evidence_json", sa.JSON(), nullable=True),
        sa.Column("provenance", sa.String(length=40), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_learning_events_user_id", "learning_events", ["user_id"])
    op.create_index("ix_learning_events_learning_path_id", "learning_events", ["learning_path_id"])


def downgrade() -> None:
    op.drop_index("ix_learning_events_learning_path_id", table_name="learning_events")
    op.drop_index("ix_learning_events_user_id", table_name="learning_events")
    op.drop_table("learning_events")
    op.drop_index("ix_studyflow_template_methods_template_version_id", table_name="studyflow_template_methods")
    op.drop_table("studyflow_template_methods")
    op.drop_index("ix_studyflow_template_versions_template_id", table_name="studyflow_template_versions")
    op.drop_table("studyflow_template_versions")
    op.drop_index("uq_studyflow_default_family", table_name="studyflow_templates")
    op.drop_index("ix_studyflow_templates_learning_path_id", table_name="studyflow_templates")
    op.drop_index("ix_studyflow_templates_user_id", table_name="studyflow_templates")
    op.drop_table("studyflow_templates")
    op.drop_index("ix_study_methods_method_id", table_name="study_methods")
    op.drop_table("study_methods")
