# WP-P2-INT-01 Stage 3 evidence

**Branch:** `cursor/wp-p2-int-01-6299`  
**Local:** `python3 -m pytest -q` → **184 passed**. INT-01 tests: 5 passed. Migration integrity OK (27 files). Rebuilds replay stability from the 24-hour baseline, retention is recomputed at read time, and incomplete observations do not count as completed.

M2/M4 are not on `main`. A minimal `learning_events` table was added so state reconstruction can run now.

Unexecuted CI is not marked passed. Merge waits on earlier packages and green checks.
