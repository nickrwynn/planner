# Addendum 002 — First-party AI strategy

**Status:** ADOPTED 2026-12-31 as written. Not an implementation authorization.  
**Frozen spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) unchanged  
**Prior adopted amendment:** [`ADDENDUM_001.md`](ADDENDUM_001.md)  
**Source:** [`reviews/2026-12-31_PHASE0_REREVIEW.md`](reviews/2026-12-31_PHASE0_REREVIEW.md)  
**Owner decision:** OD-21

This records the adopted architectural direction: prefer narrow first-party AI over per-request external APIs, without training a general foundation model from scratch. Promotion requires measured evaluation against a deterministic baseline. SFAI-001 through SFAI-012 are approved requirements. Adoption does not authorize model training, provider replacement, or AI implementation inside CI-01.

## 1. Deterministic first

These do not need an LLM:

- calendar constraint solver and independent validator
- recurrence, time zone, and time arithmetic
- schedule diff, explanations grounded in solver output, approval, commit, versioning
- rules-first mastery, retention, and evidence tracking
- numerical or symbolic verification when applicable

Structured and manual calendar functions must work with every external model provider disabled.

## 2. Narrow learned models

Candidates: schedule-intent extraction with typed schema, uncertainty, and clarification; duration and remaining-effort prediction; preferences; proposal ranking; resource/concept classification; prerequisite and method recommendations; retention estimation when evidence warrants.

A model may suggest. It must not silently relax hard constraints or commit calendar changes.

Training/eval data: synthetic diverse fixtures plus consented corrected examples, split by user/scenario/template into train/validation/holdout. Keep a deterministic baseline and compare against it. Prefer small local inference or lightweight ML where warranted.

## 3. Broad tutoring

Use a commercially permissible pretrained open-weight model. Evaluate self-hosted inference and authorized-source retrieval, then fine-tune teaching behavior: prerequisite diagnosis, alternate representations, worked and faded examples, targeted remediation, independent assessment, uncertainty, and citations. Do not claim universal correctness. Cover academic, professional, creative, practical, and language domains.

An external provider is allowed only through a policy-controlled adapter when quality, cost, or latency justify it, with privacy, consent, egress, and user cost limits. Ordinary calendar requests must not require a live provider key. No hidden fallback.

## 4. First-party infrastructure

Typed provider interface; capability routing; model/data/version registry; reproducible evaluation; per-user tenancy in inference and retrieval; bounded tools and token/time/cost budgets; redaction; opt-in training; retention and deletion; model-license review; isolation; fail-closed behavior.

A self-hosted model is not automatically trustworthy or cheaper. Reuse generic patterns from the separate HFT LLM project only after boundaries are verified. Do not mix trading data, code, or credentials with StudyFlows learner data. Do not require production inference on a developer workstation. Choose hardware after load and cost benchmarks. No agent mesh or new orchestration platform.

## 5. Evaluation before promotion

Freeze evaluation sets and thresholds before tuning. Measure structured-intent match, critical constraint recall, ambiguity detection, zero silent dropped commitments, zero invalid committed schedules, independent validator checks, alternative diversity, p50/p95 latency, abstain/failure behavior, tutoring correctness and grounding, delayed independent learning and TIC, retention, assistance, cost per successful task/user/month, concurrency, and utilization.

Do not replace a working provider merely because a self-hosted model exists. Schedule proposals remain drafts until approved. Solver truth controls explanations.

## 6. Workstream mapping

Approved requirement IDs. No AI implementation is authorized inside CI-01.

| ID | Scope | Tracker attachment |
| --- | --- | --- |
| SFAI-001 | Provider inventory, abstraction, budget hooks, security boundaries | WP-P0-AI-01 |
| SFAI-002 | Offline eval corpus and harness | WP-P0-AI-01 design; synthetic data only |
| SFAI-003 | Local inference benchmark | after AI-01 boundaries |
| SFAI-004 | Schedule intent fixtures | WP-P1-CAL-02; does not block CAL-01 |
| SFAI-005 | Narrow intent model | WP-P1-CAL-02 |
| SFAI-006 | Duration and preferences | M2 events; WP-P2-INT-02B |
| SFAI-007 | Local retrieval/embeddings | later search work; pgvector only if justified |
| SFAI-008 | Prerequisite/method models | M2/M4 evidence; WP-P1-LRN-01 |
| SFAI-009 | Teaching-model adaptation | WP-P1-LRN-01 after eval |
| SFAI-010 | Deterministic assessment/math validation | WP-P1-LRN-01 |
| SFAI-011 | Routing, quantization, latency | after benchmarks |
| SFAI-012 | Provider reduction and unit economics | starts with AI-01 usage ledger; billing remains M8 |

CAL-01 remains the deterministic calendar foundation after Gate 0B. Raw learner data is not default training data. Gate 0C still requires security, privacy, and abuse verification.

## 7. Commercial notes

Commercial terms are recorded in [`ADDENDUM_001.md`](ADDENDUM_001.md) §3: monthly `$4.99` / `$8.99`, annual `$39.99` / `$79.99`, permanent limited free tier with tight AI caps, and a 14-day Complete trial. Exact free-tier AI cap numbers remain unspecified. User data stays available and exportable on downgrade. Entitlements and inference limits are server-side. College STEM/TAMU is the marketing beachhead, not product scope. No external beta before Gate 0C.
