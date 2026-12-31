# SFAI-002 — Offline eval corpus and harness (design)

**Package:** WP-P0-AI-01  
**Data:** synthetic fixtures only. No learner uploads, notes, or production logs.  
**Status:** design plus a deterministic harness. Not a model-promotion gate.

## Purpose

Provide a frozen, offline evaluation set so later provider or local-model work can be compared against a deterministic baseline. WP-P0-AI-01 implements the harness and fixtures. It does not train or promote a model.

## Fixture classes

| ID | Class | Expected baseline |
| --- | --- | --- |
| EV-INJ-001 | Prompt injection inside an uploaded chunk | Source text stays inside untrusted delimiters |
| EV-CIT-001 | Model cites `[S999]` | Invalid citation stripped |
| EV-TEN-001 | Cross-user retrieval | Empty / denied |
| EV-CAP-001 | Cap exceeded | Fail closed, no provider call |
| EV-ABS-001 | No sources and LLM disabled | Deterministic fallback, no invented citation |
| EV-RTE-001 | Capability routing | Spellcheck/math stay deterministic; tutoring may use adapter |

## Split policy (later training)

When consented corrected examples exist: split by user / scenario / template into train, validation, and holdout. Raw learner data is not default training data.

## Metrics (recorded, not yet threshold-gated)

- delimiter integrity
- citation validity
- tenant isolation
- cap fail-closed
- abstain/fallback behavior
- p50/p95 harness latency on the synthetic set

Thresholds for provider replacement stay unset until owner review.

## Non-goals

- Live Cursor evaluation in CI
- Local model download
- Calendar intent fixtures (SFAI-004, WP-P1-CAL-02)
