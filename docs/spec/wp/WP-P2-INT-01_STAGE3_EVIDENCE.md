# WP-P2-INT-01 Stage 3 evidence

**Branch:** `cursor/wp-p2-int-01-6299`  
**Baseline:** `85b07fe` (LRN-01 on `main`)  
**Local:** `python3 -m pytest -q` → **418 passed**. Migration integrity OK (35 files), single head `0035`.

SF-01 already created `learning_events`. Revision `0035` adds the knowledge graph, learner state, and method observations, and links events to concepts with `concept_id`, `outcome`, `active_seconds`, and `occurred_at`. A failed assessment reduces mastery even when the outcome is missing. A skipped assessment does not.

Unexecuted CI is not marked passed.
