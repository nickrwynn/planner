from __future__ import annotations

from pydantic import BaseModel, Field


class CatalogProductOut(BaseModel):
    product_id: str
    plan: str
    interval: str
    price_cents: int
    currency: str = "USD"
    display_price: str


class CatalogOut(BaseModel):
    currency: str = "USD"
    trial_days: int
    trial_plan: str
    products: list[CatalogProductOut]
    plans: list[dict]


class EntitlementOut(BaseModel):
    plan: str
    source: str
    status: str
    interval: str
    trial_ends_at: str | None = None
    current_period_end: str | None = None
    expires_at: str | None = None
    features: dict
    ai_requests_per_day: int
    ai_requests_used_today: int
    ai_requests_remaining_today: int
    export_available: bool = True


class UsageOut(BaseModel):
    plan: str
    ai_requests_used_today: int
    ai_requests_per_day: int
    ai_requests_remaining_today: int
    entries: list[dict]


class TestPurchaseIn(BaseModel):
    product_id: str = Field(min_length=3, max_length=120)


class StoreKitTransactionIn(BaseModel):
    signed_transaction: str = Field(min_length=8, max_length=20000)
    product_id: str | None = Field(default=None, max_length=120)


class StoreKitRestoreIn(BaseModel):
    signed_transactions: list[str] = Field(min_length=1, max_length=20)


class StoreKitNotificationIn(BaseModel):
    signedPayload: str = Field(min_length=8, max_length=40000)


class PlanPatchIn(BaseModel):
    plan: str
