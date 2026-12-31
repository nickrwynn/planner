"""Expand AI usage ledger for isolation and free-tier caps.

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
    op.add_column("ai_usage_logs", sa.Column("capability", sa.String(length=50), nullable=True))
    op.add_column("ai_usage_logs", sa.Column("budget_plan", sa.String(length=30), nullable=True))
    op.add_column("ai_usage_logs", sa.Column("input_tokens", sa.Integer(), nullable=True))
    op.add_column("ai_usage_logs", sa.Column("output_tokens", sa.Integer(), nullable=True))
    op.add_column("ai_usage_logs", sa.Column("total_tokens", sa.Integer(), nullable=True))
    op.add_column("ai_usage_logs", sa.Column("cost_usd", sa.Float(), nullable=True))
    op.add_column("ai_usage_logs", sa.Column("latency_ms", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("ai_usage_logs", "latency_ms")
    op.drop_column("ai_usage_logs", "cost_usd")
    op.drop_column("ai_usage_logs", "total_tokens")
    op.drop_column("ai_usage_logs", "output_tokens")
    op.drop_column("ai_usage_logs", "input_tokens")
    op.drop_column("ai_usage_logs", "budget_plan")
    op.drop_column("ai_usage_logs", "capability")
