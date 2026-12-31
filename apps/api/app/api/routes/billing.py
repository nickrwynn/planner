from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.core.config import get_settings
from app.models.usage_ledger import UsageLedger
from app.models.user import User
from app.schemas.billing import (
    CatalogOut,
    EntitlementOut,
    PlanPatchIn,
    StoreKitNotificationIn,
    StoreKitRestoreIn,
    StoreKitTransactionIn,
    TestPurchaseIn,
    UsageOut,
)
from app.services.billing import (
    apply_signed_transaction,
    catalog_payload,
    entitlement_payload,
    export_user_data,
    product_by_id,
    start_trial_if_needed,
)
from app.services.storekit import sign_test_transaction, verify_signed_transaction
from sqlalchemy import select

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/catalog", response_model=CatalogOut)
def get_catalog():
    return catalog_payload()


@router.get("/entitlements", response_model=EntitlementOut)
def get_entitlements(
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    return entitlement_payload(db, user)


@router.get("/usage", response_model=UsageOut)
def get_usage(
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    payload = entitlement_payload(db, user)
    rows = (
        db.execute(
            select(UsageLedger)
            .where(UsageLedger.user_id == user.id)
            .order_by(UsageLedger.created_at.desc())
            .limit(50)
        )
        .scalars()
        .all()
    )
    return {
        "plan": payload["plan"],
        "ai_requests_used_today": payload["ai_requests_used_today"],
        "ai_requests_per_day": payload["ai_requests_per_day"],
        "ai_requests_remaining_today": payload["ai_requests_remaining_today"],
        "entries": [
            {
                "id": str(row.id),
                "kind": row.kind,
                "units": row.units,
                "endpoint": row.endpoint,
                "plan": row.plan,
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
    }


@router.post("/trial/start", response_model=EntitlementOut)
def start_trial(
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    start_trial_if_needed(db, user)
    return entitlement_payload(db, user)


@router.post("/test/purchase", response_model=EntitlementOut)
def test_purchase(
    body: TestPurchaseIn,
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    settings = get_settings()
    if settings.billing_mode_normalized() != "test" or settings.is_production_profile():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Test purchases are available only in billing test mode",
        )
    product_by_id(body.product_id, settings)
    token = sign_test_transaction(
        {
            "product_id": body.product_id,
            "transaction_id": f"test-{user.id}-{body.product_id}",
            "original_transaction_id": f"test-{user.id}-{body.product_id}",
            "bundle_id": settings.apple_iap_bundle_id,
        },
        settings.billing_test_hmac_secret,
    )
    return apply_signed_transaction(db, user, token, settings)


@router.post("/storekit/transactions", response_model=EntitlementOut)
def submit_storekit_transaction(
    body: StoreKitTransactionIn,
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    return apply_signed_transaction(db, user, body.signed_transaction)


@router.post("/storekit/restore", response_model=EntitlementOut)
def restore_storekit(
    body: StoreKitRestoreIn,
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    last = None
    for token in body.signed_transactions:
        last = apply_signed_transaction(db, user, token)
    if last is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No transactions to restore")
    return last


@router.post("/storekit/notifications")
def storekit_notifications(body: StoreKitNotificationIn, db: Session = Depends(get_db_from_request)):
    settings = get_settings()
    payload = verify_signed_transaction(body.signedPayload, settings)
    return {"ok": True, "notification": payload.get("notificationType") or payload.get("notification_type")}


@router.get("/export")
def export_account(
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    return export_user_data(db, user)


@router.patch("/entitlements")
def reject_client_plan_write(
    _body: PlanPatchIn,
    db: Session = Depends(get_db_from_request),
    user: User = Depends(get_current_user),
):
    entitlement_payload(db, user)
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Entitlements are server-authoritative",
    )
