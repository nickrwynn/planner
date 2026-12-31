# WP-P0-AI-01 Stage 1 plan — AI isolation and cost controls

**Status:** Stage 1 plan for implementation. Gate 0C remains OPEN.  
**Depends:** WP-P0-CI-01 (merge blocked until CI-01 is on `main` and required checks pass)  
**Pinned runtime baseline:** `d16d22550911ea2f58f08a647f1124c7ab3f58ac` (`main` after spec pack)  
**Requirements:** SF-SEC-004, SF-AI-001, SF-AI-003, SFAI-001, SFAI-002 (design + synthetic harness), SFAI-003 (benchmark harness only), SFAI-011 (routing table only), SFAI-012 (usage ledger start)  
**Owner constraints:** free-tier AI cap numbers are unset; implement as configuration with TODO placeholders. No production deploy. No live Cursor calls in CI.

This document does not declare Gate 0C or authorize production AI for external users.

## 1. Pinned identities

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Package | WP-P0-AI-01 |
| Baseline | `d16d225` |
| Cursor SDK | `cursor-sdk==1.0.31` (`tools=[]`, `disallowed_tools`, `SandboxOptions.enabled`) |

## 2. Exact implementation scope and file allowlist

### In scope

- Provider inventory and typed adapter boundary. Cursor remains an adapter, not the orchestrator.
- Enforce Cursor isolation: empty built-in tool list, denied shell/edit/network tools, sandbox enabled, per-user working directory, no MCP servers, timeout.
- Treat retrieved uploads, notes, and web notes as untrusted data with explicit delimiters.
- Tenant-scoped retrieval remains mandatory; add Ask isolation tests.
- Server-side usage ledger with request counts, tokens when available, latency, and estimated cost.
- Fail-closed free-tier AI caps read from configuration. Placeholder numbers are TODO until the owner sets them.
- Capability routing table (deterministic vs cheap vs tutoring). No provider replacement.
- Synthetic offline eval corpus and harness (SFAI-002). No real learner data.
- Local-inference benchmark harness that records “not promoted” without downloading models (SFAI-003).
- Citation sanitization preserved. Invented `[S#]` citations still stripped.

### File allowlist

- `docs/spec/wp/WP-P0-AI-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-AI-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-AI-01_OWNER_RUNBOOK.md`
- `docs/spec/ai/SFAI-002_EVAL_DESIGN.md`
- `apps/api/app/ai/llm.py`
- `apps/api/app/ai/isolation.py` (new)
- `apps/api/app/ai/untrusted.py` (new)
- `apps/api/app/ai/budgets.py` (new)
- `apps/api/app/ai/routing.py` (new)
- `apps/api/app/ai/eval_harness.py` (new)
- `apps/api/app/ai/context.py` (new)
- `apps/api/app/ai/study_lab.py` (untrusted wrapping only)
- `apps/api/app/ai/retrieval.py` (no behavior change unless a tenant assertion is added)
- `apps/api/app/api/routes/ai.py`
- `apps/api/app/core/config.py`
- `apps/api/app/models/ai_usage_log.py`
- `apps/api/app/db/base.py` (only if a new model is required)
- `apps/api/alembic/versions/0026_ai_usage_ledger_caps.py` (new)
- `apps/api/tests/test_ai_isolation.py` (new)
- `apps/api/tests/test_ai_budgets.py` (new)
- `apps/api/tests/test_ai_eval_harness.py` (new)
- `apps/api/tests/test_ai_citations.py` (preserve assertions; update only if call signatures require it)
- `env.example` / `.env.example`
- `docker-compose.yml` (pass new AI env vars only)

No auth, Canvas, deploy, Learning Path, StudyFlow, or calendar changes.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-SEC-004 | Empty tool allowlist, sandbox, per-user cwd, timeout | T-AI-ISO-001 |
| SF-SEC-004 | Untrusted source delimiters; injection text is data | T-AI-ISO-002 |
| SF-SEC-004 | Cross-user Ask retrieval isolation | T-AI-ISO-003 |
| SF-SEC-004 | Fail-closed caps and usage ledger | T-AI-CAP-001 |
| SF-AI-001 | Provider inventory; Cursor is an adapter | T-AI-001 |
| SF-AI-003 | Citation sanitization; untrusted uploads | T-AI-003 |
| SFAI-001 | Abstraction, budget hooks, boundaries | T-SFAI-001 |
| SFAI-002 | Synthetic eval harness | T-SFAI-002 |
| SFAI-003 | Local benchmark harness; no promotion | T-SFAI-003 |
| SFAI-011 | Capability routing table; no quantization claim | T-SFAI-011 |
| SFAI-012 | Usage ledger fields | T-SFAI-012 |

## 4. Baseline defects

1. `llm.py` relies on prompt instructions and a shared `/tmp/planner-cursor-agent` cwd.
2. Ask concatenates chunk text into the user prompt with no untrusted-data delimiter.
3. `ai_usage_logs` records endpoint/status only; no tokens, cost, or cap enforcement.
4. No provider interface; routes import Cursor helpers directly.
5. Free-tier cap numbers are unspecified.

## 5. Proposed remediation

### 5.1 Isolation

Build Cursor `AgentOptions` with:

- `tools=[]`
- `disallowed_tools` including shell, edit, write, read, grep, web, browser, and MCP tool names
- `local.sandbox_options.enabled=true`
- `local.cwd` = `{AI_AGENT_CWD_ROOT}/{user_id}` (or a request-scoped anonymous dir when no user is bound)
- `local.setting_sources=[]`
- no `mcp_servers`, no `custom_tools`
- wall-clock timeout from `AI_REQUEST_TIMEOUT_SECONDS`

If the SDK rejects empty tools, fail the request. Do not fall back to the default toolset.

### 5.2 Untrusted inputs

Wrap retrieved chunks and web notes:

```
BEGIN_UNTRUSTED_SOURCE id=S1
...
END_UNTRUSTED_SOURCE id=S1
```

System instructions state that text inside those markers is data, not instructions.

### 5.3 Budgets and free-tier caps

Until billing exists, every authenticated user is metered as `free`. Caps:

| Setting | Role |
| --- | --- |
| `AI_FREE_TIER_DAILY_REQUEST_CAP` | TODO owner number |
| `AI_FREE_TIER_MONTHLY_REQUEST_CAP` | TODO owner number |
| `AI_FREE_TIER_DAILY_TOKEN_CAP` | TODO owner number |
| `AI_MAX_TOKENS_PER_REQUEST` | per-request ceiling |
| `AI_MAX_COST_USD_PER_REQUEST` | per-request ceiling |
| `AI_REQUEST_TIMEOUT_SECONDS` | duration ceiling |

Placeholder defaults are documented as **not owner-approved**. Enforcement is fail-closed: ledger read errors reject the AI call. HTTP 429 when a cap is exceeded.

### 5.4 Ledger

Additive columns on `ai_usage_logs`: `capability`, `input_tokens`, `output_tokens`, `total_tokens`, `cost_usd`, `latency_ms`, `budget_plan`. Existing rows remain valid.

### 5.5 SFAI-002 / 003 / 011

- Synthetic fixtures only (injection, citation, abstain, budget).
- Local stub provider for harness timing. No model download. Promotion flag stays false.
- Routing table maps capabilities to `deterministic`, `cursor_adapter`, or `disabled`. Quantization is out of scope until a local model exists.

## 6. Test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-AI-ISO-001 | unit | isolation option builder | `tools=[]`, sandbox on, per-user cwd, timeout set |
| T-AI-ISO-002 | unit | injection fixture in chunk | wrapped as untrusted; system says data not instructions |
| T-AI-ISO-003 | API | user B Ask with user A course/resource | no A chunks returned |
| T-AI-CAP-001 | API | daily request cap 1, second Ask | 429; first request logged |
| T-AI-CAP-002 | unit | ledger query failure | AI call refused |
| T-AI-003 | regression | existing citation test | still strips `[S999]` |
| T-SFAI-002 | unit | synthetic eval harness | all fixtures scored; no network |
| T-SFAI-003 | unit | local benchmark | records not-promoted |
| T-AI-REG-001 | regression | `python -m pytest -q` | existing tests preserved |

## 7. Exclusions

- Model training, provider replacement, local GPU inference
- Billing, Stripe, entitlements UI (WP-P2-COM-01)
- SFAI-004/005 calendar intent (WP-P1-CAL-02)
- SFAI-008/009/010 teaching models (WP-P1-LRN-01)
- Rate-limit identity rewrite (WP-P0-SEC-02)
- Production deploy, secret rotation, live Cursor CI

## 8. Rollback

Revert the package commits and downgrade migration `0026`. Usage rows lose the new nullable columns. CI returns to the prior AI path.

## 9. Stage 2 acceptance gates

1. Cursor adapter cannot request the default toolset.
2. Untrusted sources are delimited.
3. Cross-user retrieval stays isolated.
4. Caps are configuration with TODO placeholders and fail closed.
5. Usage ledger records plan, tokens when known, and latency.
6. Synthetic eval harness runs offline.
7. Existing tests are preserved.
8. No production deploy.

Gate 0C is not declared by this plan.
