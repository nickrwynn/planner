"""calendar scheduling domain: sessions, proposals, versions

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-31
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "calendar_states",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("calendar_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default="UTC"),
        sa.Column("min_sleep_minutes", sa.Integer(), nullable=False, server_default="480"),
        sa.Column("sleep_start_local", sa.String(length=5), nullable=False, server_default="23:00"),
        sa.Column("preferences_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_table(
        "calendar_blocks",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("task_id", sa.Uuid(), sa.ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default="UTC"),
        sa.Column("locked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("splittable", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("min_session_minutes", sa.Integer(), nullable=True),
        sa.Column("max_session_minutes", sa.Integer(), nullable=True),
        sa.Column("travel_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("setup_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("recovery_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("remaining_effort_minutes", sa.Integer(), nullable=True),
        sa.Column("estimated_minutes", sa.Integer(), nullable=True),
        sa.Column("actual_minutes", sa.Integer(), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cognitive_load", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("recurrence_rule", sa.String(length=200), nullable=True),
        sa.Column("external_calendar_id", sa.String(length=200), nullable=True),
        sa.Column("external_event_id", sa.String(length=200), nullable=True),
        sa.Column("source", sa.String(length=40), nullable=False, server_default="native"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "kind IN ('event','fixed_commitment','flexible_commitment','work_session',"
            "'availability','sleep','travel','recovery')",
            name="ck_calendar_blocks_kind",
        ),
        sa.CheckConstraint("end_at > start_at", name="ck_calendar_blocks_range"),
        sa.UniqueConstraint(
            "user_id",
            "external_calendar_id",
            "external_event_id",
            name="uq_calendar_blocks_external",
        ),
    )
    op.create_index("ix_calendar_blocks_user_id", "calendar_blocks", ["user_id"])
    op.create_index("ix_calendar_blocks_task_id", "calendar_blocks", ["task_id"])
    op.create_index("ix_calendar_blocks_start_at", "calendar_blocks", ["start_at"])

    op.create_table(
        "task_dependencies",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("predecessor_task_id", sa.Uuid(), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("successor_task_id", sa.Uuid(), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("user_id", "predecessor_task_id", "successor_task_id", name="uq_task_dependencies_edge"),
        sa.CheckConstraint("predecessor_task_id <> successor_task_id", name="ck_task_dependencies_distinct"),
    )
    op.create_index("ix_task_dependencies_user_id", "task_dependencies", ["user_id"])

    op.create_table(
        "schedule_proposals",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("calendar_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("profile", sa.String(length=40), nullable=False, server_default="balanced"),
        sa.Column("scope", sa.String(length=40), nullable=False, server_default="everything"),
        sa.Column("solver_status", sa.String(length=20), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("validation_json", sa.JSON(), nullable=True),
        sa.Column("explanation_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft','approved','rejected','stale')",
            name="ck_schedule_proposals_status",
        ),
    )
    op.create_index("ix_schedule_proposals_user_id", "schedule_proposals", ["user_id"])

    op.create_table(
        "schedule_snapshots",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("calendar_version", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=80), nullable=False),
        sa.Column("snapshot_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_schedule_snapshots_user_id", "schedule_snapshots", ["user_id"])

    op.create_table(
        "calendar_audit_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("calendar_version", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("detail_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_calendar_audit_events_user_id", "calendar_audit_events", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_calendar_audit_events_user_id", table_name="calendar_audit_events")
    op.drop_table("calendar_audit_events")
    op.drop_index("ix_schedule_snapshots_user_id", table_name="schedule_snapshots")
    op.drop_table("schedule_snapshots")
    op.drop_index("ix_schedule_proposals_user_id", table_name="schedule_proposals")
    op.drop_table("schedule_proposals")
    op.drop_index("ix_task_dependencies_user_id", table_name="task_dependencies")
    op.drop_table("task_dependencies")
    op.drop_index("ix_calendar_blocks_start_at", table_name="calendar_blocks")
    op.drop_index("ix_calendar_blocks_task_id", table_name="calendar_blocks")
    op.drop_index("ix_calendar_blocks_user_id", table_name="calendar_blocks")
    op.drop_table("calendar_blocks")
    op.drop_table("calendar_states")
