# WP-P1-SF-02 Stage 1 plan — Builder, execution, gates, legacy migration

**Depends:** WP-P1-SF-01  
**Requirements:** SF-BLD-001…005, SF-BLD-007, SF-CTL-001, SF-GAT-001, SF-UX-004, SF-DAT-002, SF-PRD-003

## Scope

- Six-stage builder with add, remove, reorder, duplicate, enable/disable, and keyboard/button alternatives.
- Save creates a new template version; restore copies an old version forward.
- Execution run pins the template version.
- Stage bypass recorded as `skipped`, never `completed`.
- Default gate failure policy is targeted remediation, not full restart.
- Control modes: manual, AI-assisted (proposal requires approval), adaptive (bounded).
- Import existing `localStorage` / progress templates without silently dropping custom steps.
- Existing course StudyFlow execution UI remains available.

## Exclusions

Knowledge graph, billing, calendar writes.

## Tests

Stage order, duplicate methods, skip ≠ complete, gate remediation default, version restore, ownership, NL proposal not auto-adopted.
