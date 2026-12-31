# WP-P1-LP-02 Stage 1 plan — Natural-language Learning Path creation

**Depends:** WP-P1-LP-01  
**Requirements:** SF-LP-005  
**Also:** SF-LP-006 (no automatic enrollment or purchase)

## Scope

- Parse a natural-language request into a **draft** Learning Path.
- Show title, prior knowledge, prerequisites, curriculum, weekly budget, and assumptions.
- User inspects and edits the draft, then explicitly saves.
- Deterministic parser works with every model provider disabled.
- Optional Cursor adapter enrichment uses the AI-01 isolation and budget path.
- Never enroll in or purchase an external course.
- Optional schedule generation is out of scope (calendar packages).

## File allowlist

- `docs/spec/wp/WP-P1-LP-02_*`
- `apps/api/app/services/learning_path_nl.py` (new)
- `apps/api/app/api/routes/learning_paths.py`
- `apps/api/app/schemas/learning_path.py`
- `apps/api/tests/test_learning_path_nl.py` (new)
- `apps/web/app/paths/page.tsx`

## Tests

| ID | Case |
| --- | --- |
| T-LP-005a | FPGA example extracts title, prior knowledge, weekly minutes |
| T-LP-005b | Draft is not persisted until save |
| T-LP-005c | Save after edit creates the path |
| T-LP-006 | Draft/save does not create a course |

## Rollback

Revert the package commits. No new tables.
