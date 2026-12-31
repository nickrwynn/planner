# WP-P1-CAL-02 owner runbook

No production deploy is performed by this package.

## After merge, when you choose to release

1. Deploy the API and web images from the release SHA (includes CAL-01 migration `0026`).
2. Confirm `/calendar` still supports manual add/edit.
3. Confirm the scheduling assistant generates drafts and that Approve is required before sessions appear as accepted work.

## Rollback

Redeploy the previous images with the same secrets. CAL-01 tables can remain.

## Not in this package

External calendar writes, Canvas cookie/QR expansion, billing.
