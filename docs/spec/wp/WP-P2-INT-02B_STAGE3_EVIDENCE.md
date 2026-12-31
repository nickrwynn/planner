# WP-P2-INT-02B Stage 3 evidence

**Branch:** `cursor/wp-p2-int-02b-6299`  
**Baseline:** `8c23380` (INT-02A on `main`, Alembic head `0035`)  
**Local:** `python3 -m pytest -q` → **453 passed**. No new migration.

Low mastery or retention adds review demand. Mastery-aware drafts schedule those review sessions without writing mastery or applying intent text before approval. An unlocked review can move when a later fixed commitment overlaps it. In-progress reviews stay on the calendar, and a stale release draft is rejected. An unlocked session that starts before the regeneration window and overlaps it is regenerated with its full minutes, so approval does not drop scheduled time. A recurring series regenerated from an overlapping occurrence does not keep the old row beside the replacement sessions.

Unexecuted CI is not marked passed.
