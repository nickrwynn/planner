from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class LearningEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "learning_events"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_id: Mapped[UUID | None] = mapped_column(ForeignKey("kg_nodes.id", ondelete="SET NULL"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    method_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    assistance_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(40), nullable=True)
    active_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    provenance: Mapped[str] = mapped_column(String(40), nullable=False, default="user")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class KgNode(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "kg_nodes"
    __table_args__ = (
        CheckConstraint(
            "node_type IN ('learning_path','course','chapter','concept','skill','definition',"
            "'theorem','formula','procedure','resource','assignment','problem','assessment',"
            "'misconception','project')",
            name="ck_kg_nodes_type",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    node_type: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str | None] = mapped_column(String, nullable=True)
    provenance: Mapped[str] = mapped_column(String(40), nullable=False, default="user")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    user_corrected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    knowledge_kind: Mapped[str | None] = mapped_column(String(40), nullable=True)


class KgEdge(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "kg_edges"
    __table_args__ = (
        UniqueConstraint("user_id", "source_id", "target_id", "rel_type", name="uq_kg_edges_triple"),
        CheckConstraint(
            "rel_type IN ('requires','explains','tests','applies','contrasts_with','is_part_of',"
            "'depends_on','generalizes','specializes','demonstrates','reinforces')",
            name="ck_kg_edges_rel",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    source_id: Mapped[UUID] = mapped_column(ForeignKey("kg_nodes.id", ondelete="CASCADE"), nullable=False)
    target_id: Mapped[UUID] = mapped_column(ForeignKey("kg_nodes.id", ondelete="CASCADE"), nullable=False)
    rel_type: Mapped[str] = mapped_column(String(40), nullable=False)
    provenance: Mapped[str] = mapped_column(String(40), nullable=False, default="user")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    user_corrected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class LearnerState(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "learner_states"
    __table_args__ = (UniqueConstraint("user_id", "concept_id", name="uq_learner_states_user_concept"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_id: Mapped[UUID] = mapped_column(ForeignKey("kg_nodes.id", ondelete="CASCADE"), nullable=False)
    mastery: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    retention: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stability_hours: Mapped[float] = mapped_column(Float, nullable=False, default=24.0)
    last_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    successful_retrievals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_retrievals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    independent_successes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    assisted_successes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    transfer_successes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    uncertainty: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    dimensions_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    explanation: Mapped[str | None] = mapped_column(String, nullable=True)


class MethodObservation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "method_observations"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    method_id: Mapped[str] = mapped_column(String(80), nullable=False)
    template_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    active_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    competence_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    competence_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    independent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    assistance_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    outcome: Mapped[str] = mapped_column(String(40), nullable=False, default="completed")
