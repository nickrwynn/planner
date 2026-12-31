"""Add learning_paths and course compatibility associations.

Revision ID: 0027
Revises: 0026
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "learning_paths",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("kind", sa.String(length=40), nullable=False, server_default="general"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("source", sa.String(length=40), nullable=False, server_default="manual"),
        sa.Column("source_type", sa.String(length=50), nullable=True),
        sa.Column("source_ref", sa.String(length=200), nullable=True),
        sa.Column("source_institution", sa.String(length=300), nullable=True),
        sa.Column("legacy_course_id", sa.Uuid(as_uuid=True), sa.ForeignKey("courses.id", ondelete="SET NULL"), nullable=True),
        sa.Column("code", sa.String(length=50), nullable=True),
        sa.Column("term", sa.String(length=50), nullable=True),
        sa.Column("color", sa.String(length=20), nullable=True),
        sa.Column("objectives_json", sa.JSON(), nullable=True),
        sa.Column("target_competence", sa.Text(), nullable=True),
        sa.Column("prior_knowledge", sa.Text(), nullable=True),
        sa.Column("prerequisites_json", sa.JSON(), nullable=True),
        sa.Column("curriculum_json", sa.JSON(), nullable=True),
        sa.Column("weekly_minutes_budget", sa.Integer(), nullable=True),
        sa.Column("target_completion_date", sa.String(length=20), nullable=True),
        sa.Column("estimated_effort_hours", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("legacy_course_id", name="uq_learning_paths_legacy_course_id"),
    )
    op.create_index("ix_learning_paths_user_id", "learning_paths", ["user_id"])
    op.create_index("ix_learning_paths_legacy_course_id", "learning_paths", ["legacy_course_id"])

    op.add_column("resources", sa.Column("learning_path_id", sa.Uuid(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_resources_learning_path_id",
        "resources",
        "learning_paths",
        ["learning_path_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_resources_learning_path_id", "resources", ["learning_path_id"])

    op.add_column("notebooks", sa.Column("learning_path_id", sa.Uuid(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_notebooks_learning_path_id",
        "notebooks",
        "learning_paths",
        ["learning_path_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_notebooks_learning_path_id", "notebooks", ["learning_path_id"])

    op.add_column("study_flows", sa.Column("learning_path_id", sa.Uuid(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_study_flows_learning_path_id",
        "study_flows",
        "learning_paths",
        ["learning_path_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_study_flows_learning_path_id", "study_flows", ["learning_path_id"])

    bind = op.get_bind()
    dialect = bind.dialect.name
    uuid_expr = "gen_random_uuid()" if dialect == "postgresql" else "lower(hex(randomblob(16)))"
    op.execute(
        f"""
        INSERT INTO learning_paths (
            id, user_id, title, kind, status, source, source_type, source_ref,
            legacy_course_id, code, term, color, created_at, updated_at
        )
        SELECT {uuid_expr}, c.user_id, c.name, 'academic_course', 'active',
               CASE WHEN c.source_type = 'canvas' THEN 'canvas' ELSE 'manual' END,
               c.source_type, c.source_ref, c.id, c.code, c.term, c.color,
               c.created_at, c.updated_at
        FROM courses c
        WHERE NOT EXISTS (
            SELECT 1 FROM learning_paths p WHERE p.legacy_course_id = c.id
        )
        """
    )
    op.execute(
        """
        UPDATE resources
        SET learning_path_id = (
            SELECT p.id FROM learning_paths p WHERE p.legacy_course_id = resources.course_id
        )
        WHERE course_id IS NOT NULL AND learning_path_id IS NULL
        """
    )
    op.execute(
        """
        UPDATE notebooks
        SET learning_path_id = (
            SELECT p.id FROM learning_paths p WHERE p.legacy_course_id = notebooks.course_id
        )
        WHERE course_id IS NOT NULL AND learning_path_id IS NULL
        """
    )
    op.execute(
        """
        UPDATE study_flows
        SET learning_path_id = (
            SELECT p.id FROM learning_paths p WHERE p.legacy_course_id = study_flows.course_id
        )
        WHERE learning_path_id IS NULL
        """
    )


def downgrade() -> None:
    op.drop_index("ix_study_flows_learning_path_id", table_name="study_flows")
    op.drop_constraint("fk_study_flows_learning_path_id", "study_flows", type_="foreignkey")
    op.drop_column("study_flows", "learning_path_id")
    op.drop_index("ix_notebooks_learning_path_id", table_name="notebooks")
    op.drop_constraint("fk_notebooks_learning_path_id", "notebooks", type_="foreignkey")
    op.drop_column("notebooks", "learning_path_id")
    op.drop_index("ix_resources_learning_path_id", table_name="resources")
    op.drop_constraint("fk_resources_learning_path_id", "resources", type_="foreignkey")
    op.drop_column("resources", "learning_path_id")
    op.drop_index("ix_learning_paths_legacy_course_id", table_name="learning_paths")
    op.drop_index("ix_learning_paths_user_id", table_name="learning_paths")
    op.drop_table("learning_paths")
