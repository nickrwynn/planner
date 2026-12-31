"""Six-stage StudyFlow execution runs.

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "studyflow_executions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("learning_path_id", sa.Uuid(as_uuid=True), sa.ForeignKey("learning_paths.id", ondelete="SET NULL"), nullable=True),
        sa.Column("template_id", sa.Uuid(as_uuid=True), sa.ForeignKey("studyflow_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("control_mode", sa.String(length=30), nullable=False),
        sa.Column("current_stage_key", sa.String(length=40), nullable=False),
        sa.Column("current_method_index", sa.Integer(), nullable=False),
        sa.Column("stage_states_json", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_studyflow_executions_user_id", "studyflow_executions", ["user_id"])
    op.create_index("ix_studyflow_executions_learning_path_id", "studyflow_executions", ["learning_path_id"])
    op.create_index("ix_studyflow_executions_template_id", "studyflow_executions", ["template_id"])


def downgrade() -> None:
    op.drop_index("ix_studyflow_executions_template_id", table_name="studyflow_executions")
    op.drop_index("ix_studyflow_executions_learning_path_id", table_name="studyflow_executions")
    op.drop_index("ix_studyflow_executions_user_id", table_name="studyflow_executions")
    op.drop_table("studyflow_executions")
