"""Track which default template a user copy was forked from.

Revision ID: 0034
Revises: 0033
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "studyflow_templates",
        sa.Column("source_template_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_studyflow_templates_source_template_id",
        "studyflow_templates",
        "studyflow_templates",
        ["source_template_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_studyflow_templates_source_template_id",
        "studyflow_templates",
        ["source_template_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_studyflow_templates_source_template_id", table_name="studyflow_templates")
    op.drop_constraint("fk_studyflow_templates_source_template_id", "studyflow_templates", type_="foreignkey")
    op.drop_column("studyflow_templates", "source_template_id")
