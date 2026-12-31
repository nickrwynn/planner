# WP-P2-INT-02 Stage 1 plan — Learning-to-calendar contract

The tracker splits the retired combined package into **WP-P2-INT-02A** (basic, M2+M3) and **WP-P2-INT-02B** (mastery-aware, M5). This package lands the shared demand contract only: the learning engine emits scheduling requirements; the calendar never writes mastery.

**Requirement:** SF-CAL-014 (shared contract)

## In scope

- `GET /learning/demand` returns stage/session demand, estimated duration, exam/task deadlines.
- Demand is read-only with respect to mastery and the accepted calendar.

## Out of scope

- Approving calendar changes (02A/02B).
- Mastery-aware duration updates (02B).

## Rollback

Revert this package’s commits.
