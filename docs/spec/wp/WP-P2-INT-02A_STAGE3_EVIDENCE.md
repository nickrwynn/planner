# WP-P2-INT-02A Stage 3 evidence

**Branch:** `cursor/wp-p2-int-02a-6299`  
**Baseline:** `e1ae231` (LRN-01 follow-up on `main`, Alembic head `0035`)  
**Local:** `python3 -m pytest -q` → **441 passed**. No new migration.

This package includes the read-only learning-to-calendar demand contract. Demand items, including started StudyFlow runs, become draft proposals. Intent text does not mutate the calendar before approval. Reject leaves the calendar unchanged; approve creates work sessions only after approval. A later covering StudyFlow task drops the earlier synthetic sitting so the same work is not kept twice.

Unexecuted CI is not marked passed.
