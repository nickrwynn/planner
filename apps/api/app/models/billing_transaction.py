from __future__ import annotations

from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


class BillingTransaction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "billing_transactions"
    __table_args__ = (UniqueConstraint("original_transaction_id", name="uq_billing_transactions_original_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    original_transaction_id: Mapped[str] = mapped_column(String(120), nullable=False)
    product_id: Mapped[str] = mapped_column(String(120), nullable=False)
    plan: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")
