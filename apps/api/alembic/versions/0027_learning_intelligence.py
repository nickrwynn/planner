"""learning intelligence: events, graph, learner state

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
        "kg_nodes",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("node_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("body", sa.String(), nullable=True),
        sa.Column("provenance", sa.String(length=40), nullable=False, server_default="user"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1"),
        sa.Column("user_corrected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("knowledge_kind", sa.String(length=40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "node_type IN ('learning_path','course','chapter','concept','skill','definition',"
            "'theorem','formula','procedure','resource','assignment','problem','assessment',"
            "'misconception','project')",
            name="ck_kg_nodes_type",
        ),
    )
    op.create_index("ix_kg_nodes_user_id", "kg_nodes", ["user_id"])

    op.create_table(
        "kg_edges",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.Uuid(), sa.ForeignKey("kg_nodes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_id", sa.Uuid(), sa.ForeignKey("kg_nodes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rel_type", sa.String(length=40), nullable=False),
        sa.Column("provenance", sa.String(length=40), nullable=False, server_default="user"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1"),
        sa.Column("user_corrected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("user_id", "source_id", "target_id", "rel_type", name="uq_kg_edges_triple"),
        sa.CheckConstraint(
            "rel_type IN ('requires','explains','tests','applies','contrasts_with','is_part_of',"
            "'depends_on','generalizes','specializes','demonstrates','reinforces')",
            name="ck_kg_edges_rel",
        ),
    )
    op.create_index("ix_kg_edges_user_id", "kg_edges", ["user_id"])

    op.create_table(
        "learning_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_id", sa.Uuid(), sa.ForeignKey("kg_nodes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("method_id", sa.String(length=80), nullable=True),
        sa.Column("assistance_level", sa.String(length=40), nullable=True),
        sa.Column("outcome", sa.String(length=40), nullable=True),
        sa.Column("active_seconds", sa.Integer(), nullable=True),
        sa.Column("evidence_json", sa.JSON(), nullable=True),
        sa.Column("provenance", sa.String(length=40), nullable=False, server_default="user"),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_learning_events_user_id", "learning_events", ["user_id"])

    op.create_table(
        "learner_states",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_id", sa.Uuid(), sa.ForeignKey("kg_nodes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mastery", sa.Float(), nullable=False, server_default="0"),
        sa.Column("retention", sa.Float(), nullable=False, server_default="0"),
        sa.Column("stability_hours", sa.Float(), nullable=False, server_default="24"),
        sa.Column("last_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("successful_retrievals", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_retrievals", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("independent_successes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("assisted_successes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("transfer_successes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("uncertainty", sa.Float(), nullable=False, server_default="1"),
        sa.Column("dimensions_json", sa.JSON(), nullable=True),
        sa.Column("explanation", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("user_id", "concept_id", name="uq_learner_states_user_concept"),
    )
    op.create_index("ix_learner_states_user_id", "learner_states", ["user_id"])

    op.create_table(
        "method_observations",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("method_id", sa.String(length=80), nullable=False),
        sa.Column("template_key", sa.String(length=100), nullable=True),
        sa.Column("active_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("competence_before", sa.Float(), nullable=True),
        sa.Column("competence_after", sa.Float(), nullable=True),
        sa.Column("independent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("assistance_level", sa.String(length=40), nullable=True),
        sa.Column("outcome", sa.String(length=40), nullable=False, server_default="completed"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_method_observations_user_id", "method_observations", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_method_observations_user_id", table_name="method_observations")
    op.drop_table("method_observations")
    op.drop_index("ix_learner_states_user_id", table_name="learner_states")
    op.drop_table("learner_states")
    op.drop_index("ix_learning_events_user_id", table_name="learning_events")
    op.drop_table("learning_events")
    op.drop_index("ix_kg_edges_user_id", table_name="kg_edges")
    op.drop_table("kg_edges")
    op.drop_index("ix_kg_nodes_user_id", table_name="kg_nodes")
    op.drop_table("kg_nodes")
