# WP-P2-INTG-01 Stage 3 evidence

**Branch:** `cursor/wp-p2-intg-01-6299`  
**Baseline:** `bb9c96c` (INT-02B on `main`, Alembic head `0035`)  
**Local:** `python3 -m pytest -q` → **471 passed**. No new migration.

ICS import unfolds folded lines, honors TZID and DURATION, keeps date-only dues on the local day, expands weekly, monthly, and yearly RRULE occurrences, removes cancelled and excluded occurrences, and matches Canvas assignments by exact id without overwriting a precise Canvas due time. Reimport reconciles changed and cancelled rows.

Canvas cookie/QR routes were not modified. ICS import uses pasted feed bodies; live fetch is disabled. Syllabus extract stays draft until approve. Grade forecast refuses empty scores.

Unexecuted CI is not marked passed.
