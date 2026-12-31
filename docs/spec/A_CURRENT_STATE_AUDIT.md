# A. Current-state audit

**Baseline:** `9d023630edc930d7c36efb27ffe8c121306d8e6e` (iOS build 22)  
**Audit date:** 2026-12-31  
**Amended:** 2026-12-31 per [`ADDENDUM_001.md`](ADDENDUM_001.md) and the adopted independent review  
**Method:** Read-only inspection of source, migrations, configs, tests, workflows, and infra. Existing docs were treated as claims to verify. `docs/FUNCTIONALITY.md` on PR #1 (`cursor/functionality-writeup-b1c1`) was used as a starting index and then checked against code.  
**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) (frozen). Later owner decisions live in the addenda and [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md). This audit remains a baseline snapshot: TestFlight still uses sslip.io, and Canvas cookie/QR authorization is still unknown.

This audit does not change application code.

## 1. Verdict

StudyFlows is a working academic MVP with real ingestion, Canvas sync, PDF reading, handwriting, notes, a course-scoped study loop, and a manual calendar. It is **not** yet the universal learning and intelligent time-management system in the master spec.

The current organizing entity is `courses`. StudyFlows are per-course JSON-backed sequences, not a six-stage method registry. The calendar is a task month-grid with deterministic “what next” scoring, not an optimizer. Auth, CI, deploy, and storage have production blockers that should be fixed before major feature work.

Phase 0 exit criterion in spec §75 is **not met**. CI on this SHA is red. TestFlight users can remain “signed in” while APIs return `Invalid bearer token`.

## 2. Runtime architecture (as implemented)

```
[Browser / Capacitor iOS WKWebView]
        | HTTPS, remote URL
        v
[Next.js 14 :3000] --rewrite /backend/*--> [FastAPI :8000]
                                                |
                         +----------------------+----------------------+
                         v                      v                      v
                   [Postgres 16]           [Redis 7]            [local disk /data/uploads]
                                                ^
                                                |
                                         [worker: Redis wake + Postgres claim]
```

| Piece | Path | Reality |
| --- | --- | --- |
| Web | `apps/web` | Next.js App Router, PWA manifest, Capacitor 8 iOS shell |
| API | `apps/api` | FastAPI modular-ish monolith, Alembic `0001`–`0025` |
| Worker | `apps/worker` | Imports `app.*`; parse/index jobs |
| Packages | `packages/` | Empty placeholder |
| Compose | `docker-compose.yml` | postgres, redis, api, worker, web; **publishes DB and Redis ports** |
| Infra in repo | `infra/postgres/pg_hba.conf` | `trust` for all hosts |
| Missing infra | `infra/aws/user-data.sh` | Referenced by Lightsail script; **not in the repository** |

iOS app `com.studyflows.app` loads a **remote** hosted URL (`apps/web/capacitor.config.ts`, default `https://54.174.177.206.sslip.io`). Native plugins: Canvas login, handwriting, text assist (`BridgeViewController.swift`).

## 3. Implemented functionality

### 3.1 Auth and accounts

| Capability | Status | Evidence |
| --- | --- | --- |
| Email/password register and login | Implemented | `apps/api/app/api/routes/auth.py`, `apps/web/app/login/login-form.tsx` |
| JWT HS256, claims `sub`/`iat`/`exp` | Implemented | `apps/api/app/services/auth_passwords.py`, `apps/api/app/api/deps.py` |
| Default TTL 720 hours (30 days) | Implemented | `Settings.auth_jwt_ttl_hours = 720` |
| Token stored in `localStorage` (`aos_access_token`, `aos_auth_user`) | Implemented | `apps/web/lib/auth.ts` |
| Client-only logout | Implemented | `AppNav.tsx` clears localStorage |
| `GET /auth/me` | Implemented on API | Web shell **never calls it** |
| Refresh tokens, revoke, password reset, email verify, MFA | Missing | No routes or tables |
| Register claims passwordless user rows | Implemented | `auth.py` lines 58–69; tested in `test_auth_register_login.py` |

Production profile refuses weak JWT secrets, non-bearer auth, wildcard CORS, and disabled rate limits (`apps/api/app/main.py`).

### 3.2 Dashboard, courses, tasks

- Dashboard (`apps/web/app/page.tsx`) emphasizes Canvas connect, theme, read-aloud, health, counts, next/upcoming tasks, failed indexing.
- Courses CRUD; Canvas vs manual via `source_type`/`source_ref`.
- Course “grade” is weighted **task completion** (`apps/api/app/services/courses.py` `grade_summary`). UI labels it `% complete`, which matches completion, not Canvas grades (`apps/web/app/courses/[id]/page.tsx`). Spec §56 still applies if later UI copy drifts toward “grade”.
- Tasks may be personal (`course_id` nullable, migration `0021`).
- Planner kinds live in `tasks.logistics_json.kind`.

### 3.3 Calendar / planner

`apps/web/app/calendar/page.tsx` (~1322 lines) is a manual month planner: events, todos, homework, reading, notes, focus, StudyFlow items, labels, catalog attach, difficulty colors.

Backend `GET /planner/next` and `/upcoming` score open tasks by overdue, due soon, weight, estimated minutes (`apps/api/app/services/planner.py`).

**Missing vs spec Part IV:** natural-language scheduling, optimizer, alternatives, drafts/versions, locks, task vs work-session split, Google/Apple/Outlook calendar, workload feasibility, undo/restore of generated schedules.

### 3.4 Resources, ingestion, search

Implemented: upload/batch upload (PDF, text, images; 20 MB), client scan-to-PDF with Tesseract.js text layer, Google Drive import, Canvas file/module/page import, nested child resources, chapter/section regex detection, keyword search, optional JSON embeddings.

Worker indexes PDFs with `pypdf` text extraction only. Image-only PDFs without a text layer are not OCR’d server-side unless uploaded as images.

`GET /resources/{id}/content` returns **501** for `s3://` paths. `boto3` is not in `apps/api/requirements.txt`.

Search comment in `apps/api/app/api/routes/search.py` still says “Phase 3.5 will add embeddings + pgvector”. Embeddings, when enabled, are JSON arrays on `resource_chunks.embedding`.

### 3.5 Canvas and Google

Canvas modes in code: native iPad session capture, pasted session cookie, OAuth developer key, QR/`mobile_verify`, PAT. Sync upserts courses, assignments→tasks, syllabus, files when listable, modules, page HTML extraction.

Google integration is **Drive readonly**, not Calendar.

Canvas default URL is `https://canvas.tamu.edu`. Email→URL mapping is TAMU-only (`apps/web/lib/canvas-school.ts`).

### 3.6 StudyFlows (current product meaning)

Current StudyFlows are a **course-scoped excerpt study loop**, not the spec’s six-stage lifecycle.

- Backend tables: `study_flows`, `study_flow_runs`, `study_flow_steps` (migration `0020`). Flow uniqueness is `(user_id, course_id, template_key)`. `course_id` is required.
- Backend default step keys: `read`, `highlight_ask`, `summarize`, `review` (`apps/api/app/schemas/study_flow.py`).
- UI default template (`apps/web/lib/studyflow-actions.ts`): comment → sample problem → summarize → flashcards → hide/recall/summarize → quiz gate with `restart_sequence`.
- Rich state is `progress_json.studyflow_v2` plus a localStorage template `studyflow_template:{courseId}`.
- Summary scoring is token overlap, not an LLM (`score_summary` in `apps/api/app/services/study_flows.py`).
- StudyFlows page is ~1631 lines.

Reusable pieces: PDF reader, excerpting, quiz/flashcards/sample problems, effort timers, notebook paper, save-to-notes, schedule excerpt on calendar, in-progress nav.

### 3.7 Notes, handwriting, Study Lab, Ask

- Notebooks → documents → pages; page text indexed as synthetic resources.
- `/notes` handwriting is “minimal save/load only”.
- StudyFlows notebook paper: Pencil vs finger, on-device math→LaTeX, Apple Vision, cloud `/ai/handwriting`, Tesseract fallback.
- Study Lab generates summary/flashcards/quiz/sample problems via Cursor SDK.
- Ask pane retrieves chunks, optional Wikipedia, Cursor completion. No prompt-injection isolation beyond “do not edit files / run shell”. Uploaded source text is concatenated into the prompt (`apps/api/app/api/routes/ai.py`).

### 3.8 Navigation

Primary nav: Dashboard, Courses, Calendar (`AppNav.tsx`). `/tasks`, `/resources`, `/notebooks`, `/notes`, `/search`, `/study-lab` remain reachable by URL. Spec §48 navigation is not implemented.

## 4. Data model (actual tables)

From `apps/api/app/db/base.py` and migrations `0001`–`0025`:

`users`, `courses`, `tasks`, `resources`, `resource_chunks`, `resource_lifecycle_events`, `background_jobs`, `dead_letter_jobs`, `notebooks`, `note_documents`, `note_pages`, `study_flows`, `study_flow_runs`, `study_flow_steps`, `study_artifacts`, `ai_conversations`, `ai_messages`, `ai_usage_logs`, `integration_credentials`, `planner_labels`.

**Absent vs spec §60 conceptual entities:** learning paths, concepts/skills graph, method registry, template versions, learning event ledger, learner state, review schedule, availability, schedule proposals/versions, sessions/devices, entitlements, usage ledger, audit events.

`users.password_hash` is nullable (migration `0023`), which enables the claim-on-register path.

## 5. Partial, stubbed, or docs-only

| Item | Reality |
| --- | --- |
| Six-stage StudyFlow / method registry / drag-and-drop builder | Not present |
| Learning Paths | Not present; courses are the root |
| AI calendar optimizer | Not present |
| Google/Apple/Outlook calendar | Not present |
| S3 durable storage | `put_object` and `delete_object` exist in `s3.py`, but `boto3` is not in requirements and content GET returns 501 for `s3://` |
| pgvector | Feasibility doc only |
| Persistent PDF annotation layer | Roadmap only; highlights are selection-based |
| Password recovery / session revoke | Missing |
| Billing / entitlements | Missing |
| PWA install hint | Component returns null |
| `AuthGate` | Pass-through |
| Microphone / speech recognition | Info.plist string only |
| Gradescope | R&D doc only |
| Native non-WebView iOS client | Not built |
| `scripts/setup-desktop-stability.sh` | Empty |
| `infra/aws/` | Missing |

## 6. CI, tests, and current main status

GitHub Actions CI on `9d02363` (run `52936071903`, 2026-12-31):

| Job | Result |
| --- | --- |
| `migrations` | success |
| `web_lint` | success |
| `api_tests_postgres` | success (runs inside API container with `PYTHONPATH=/app`) |
| `worker_smoke` | success |
| `api_tests` | **failure** |
| `e2e` | **failure** |

`api_tests` log:

```
ImportError while loading conftest '.../apps/api/tests/conftest.py'.
from app.core.config import get_settings
E   ModuleNotFoundError: No module named 'app'
```

Cause: CI runs the `pytest` console script with `working-directory: apps/api` and no `PYTHONPATH` / pytest `pythonpath`. Reproduced locally: `python -m pytest` from `apps/api` collected 145 tests; the `pytest` script failed with the same `ModuleNotFoundError`. Docker/Make hide this because the API image sets `PYTHONPATH=/app`.

`e2e` on this SHA failed **before tests ran**:

```
Playwright does not support chromium on ubuntu26.04-x64
```

`package.json` allows `@playwright/test` `^1.54.2`; CI resolved Playwright 1.59.1. Independently, the e2e job starts Compose with `AUTH_MODE=dev`, so even a green e2e run would not cover bearer login.

API unit tests default to SQLite and `AUTH_MODE=dev` in `conftest.py`. Bearer coverage exists in `test_auth_bearer.py` and `test_auth_register_login.py` via monkeypatch. There are no native Swift tests and no live Canvas/Google/Cursor CI tests.

## 7. Deployment and operations

- Local: `make up` with `env.example`.
- Lightsail script `scripts/aws-lightsail-up.ps1` generates **new** Postgres and JWT secrets on every run, rewrites `/opt/studyflows/.env`, and references missing `infra/aws/user-data.sh`.
- TestFlight workflow hardcodes `CAP_SERVER_URL: https://54.174.177.206.sslip.io`.
- Docs also mention CloudFront, `mystudyflow.app`, and Cloudflare Tunnel. Public origin is not single-sourced.
- Storage default is local disk on the API/worker bind mount `./data`.
- Production runbooks exist but ship-gate docs are stale (April 2026 candidate) relative to current CI failures.
- `docs/architecture/worker-queue-evaluation.md` still says there is no DLQ; code has leases and `dead_letter_jobs`.
- `docs/product/ios-client-readiness.md` still describes iOS as deferred.

## 8. Section 63 — Invalid bearer token (no screenshot available)

The screenshot was not provided. The following is reconstructed from code. It is a **likely** explanation, not a live production trace.

### Observed UI contract

1. `AppShell` treats the user as signed in if `localStorage.aos_access_token` is any non-empty string. It does not call `/auth/me` and does not inspect `exp`.
2. Dashboard `Promise.all` includes authenticated `/courses`, `/tasks`, `/resources`, `/planner/*`. On failure it sets `error` to the API `detail` string via `toErrorMessage`.
3. `CanvasConnectPanel.refresh()` calls `GET /integrations/canvas/status`, which depends on `get_current_user`. On failure it displays `toErrorMessage(e)` in red.
4. API bearer failures use exact details: `Missing bearer token`, `Invalid bearer token`, `Unknown user` (`deps.py`). Decode errors of any kind, including expiry and bad signature, collapse to `Invalid bearer token`.
5. `api.ts` never clears the session on 401.

That combination produces exactly the reported pattern: dashboard unavailable, Canvas status failure, raw `Invalid bearer token`, chrome still looking signed in.

### Ranked likely root causes

| Rank | Cause | Why it fits | Evidence still needed |
| --- | --- | --- | --- |
| 1 | JWT signing secret changed under a persisted WebView token | iOS WebView keeps `localStorage` across launches. Lightsail script mints a new `AUTH_JWT_SECRET` every run and overwrites `.env`. Old tokens fail HMAC and become `Invalid bearer token`. | Compare deploy timestamps with TestFlight report; inspect whether production `.env` secret is stable. Do not print secret values. |
| 2 | Token expired (30-day TTL) with no refresh | Default TTL is 720 hours. After expiry, same UI path. | Decode `exp` from a redacted client token locally; check last login date. |
| 3 | User row missing (`Unknown user`) | Would show `Unknown user`, not `Invalid bearer token`, unless the client maps poorly. Dashboard uses raw detail, so this is less likely if the screenshot text is exact. | API logs for `/courses` 401 detail. |
| 4 | Issuer/audience mismatch | Only if production set `AUTH_JWT_ISSUER`/`AUDIENCE` after tokens were minted without those claims. Current `env.example` leaves them empty; Lightsail `.env` snippet does not set them. | Confirm production env names only. |
| 5 | Pointing TestFlight at a different host than the one that issued the token | Capacitor loads a remote origin; token is origin-scoped. A host change looks like signed-in UI with failing APIs if old storage somehow remained, but origin change usually isolates storage. | Confirm `CAP_SERVER_URL` history vs user device. |
| 6 | CORS / mixed origin | Would typically fail fetch without a JSON `Invalid bearer token` body. Less likely if that exact string appeared. | Browser/network log. |

WKWebView persistence of the hosted origin’s `localStorage` is expected. The Canvas login plugin uses a **non-persistent** data store; that affects Canvas cookies, not the StudyFlows JWT.

### Proposed fix (do not implement in this run)

Work packages in the amended tracker:

1. `WP-P0-AUTH-01`: on app boot, call `GET /auth/me`. Distinguish invalid session from temporary network/server failure. Do not treat every 401 as a StudyFlows logout, including Canvas authorization failures.
2. `WP-P0-OPS-02`: keep `AUTH_JWT_SECRET` and `INTEGRATIONS_SECRET` stable across deploys; separate signing, OAuth-state, and encryption keys with a credential migration.
3. `WP-P0-AUTH-03`: refresh, revocation, secure session storage; shorten access-token TTL only after refresh exists and Compose actually propagates TTL.
4. Replace user-facing `Invalid bearer token` with recovery copy.
5. Add bearer-mode e2e for expired and wrong-signature tokens in CI-01 / AUTH-01 as scoped.

Three separate issues must stay distinct:

| Issue | Status |
| --- | --- |
| Invalid tokens leave the frontend looking signed in | Confirmed from source |
| Lightsail deployment script regenerates signing secrets | Confirmed from source (`New-AppSecret` every run, then `.env` overwrite) |
| A secret change caused the specific TestFlight failure | **Not proven** |

Secret rotation remains a plausible causal hypothesis, not a confirmed production trace. Required evidence: last successful login time, token `exp` (redacted), deploy timestamps, key-version history, effective issuer/audience, TestFlight origin, fresh login + `/auth/me`, and a controlled staging redeploy. Do not record raw JWTs or secrets.

`docker-compose.yml` does not pass `AUTH_JWT_TTL_HOURS`, so a deployed TTL override in `.env` would not reach the API container unless Compose is updated.

## 9. Security and integrity risks (summary)

Detailed in [`I_SECURITY_PRODUCTION_READINESS.md`](I_SECURITY_PRODUCTION_READINESS.md). Independent verification of SEC-NEW-01…07 is in §13 of this audit.

1. JWT in `localStorage`, 30-day TTL, no revoke, no 401 recovery.
2. Account claiming for any `password_hash IS NULL` row, including in bearer/production mode.
3. Canvas session cookies and unofficial QR/`mobile_verify` client impersonation.
4. Custom HMAC stream cipher for integration secrets; key falls back to the JWT secret.
5. Compose publishes Postgres `5432` and Redis `6379`; `pg_hba` is `trust`. Actual internet exposure of the live host is unverified.
6. Rate limiter fails open and keys identity from unauthenticated headers.
7. CSP allows `'unsafe-inline'` scripts.
8. S3 write/delete exist but retrieval and `boto3` packaging are incomplete; local disk is the durable store.
9. Lightsail deploy incomplete, secret-unstable, ignores health-check failure, disables SSH host-key checks.
10. CI `api_tests` and `e2e` red on baseline SHA.
11. AI prompts ingest untrusted resource text; Cursor isolation is not demonstrated.
12. Access-token and OAuth-state JWTs can share a signing key; bearer validation does not require an access-token purpose.
13. Browser/server shared bearer fallbacks via `NEXT_PUBLIC_*` / `API_BEARER_TOKEN`.
14. Web Docker build uses `--frozen-lockfile=false` and does not copy `pnpm-lock.yaml`.

## 10. Reusable components

Keep and evolve:

- Ownership-checked FastAPI routes and user_id columns.
- Resource lifecycle, job leases, dead-letter replay.
- PDF reader, scan pipeline, chapter detection.
- Handwriting / math recognition stack and Pencil handling.
- Notes persistence and note-page indexing.
- Canvas sync repair logic (after credential-policy review).
- Google Drive import.
- Calendar month UI as the manual editor under a future proposal layer.
- Existing StudyFlow excerpt/effort/quiz pieces as method implementations inside the six-stage registry.
- Production startup guards.

## 11. Gaps against the master spec

| Spec area | Current state |
| --- | --- |
| Universal Learning Paths | Courses only; LMS-shaped IA |
| Six-stage lifecycle | Not present; current flow is retrieve/practice on excerpts |
| Drag-and-drop method builder | Local per-course step list only |
| Initial learning / confusion / prerequisites | Ask + explanations exist; no diagnosis loop |
| Knowledge graph / learner state / event ledger | Missing |
| AI calendar | Manual calendar + heuristic next task |
| Learning ↔ calendar shared state | Excerpt can create a calendar task; no stage scheduling |
| Server-authoritative templates | Templates primarily localStorage |
| Auth hardening | Partial JWT; no sessions |
| Production readiness | Single-node beta with known deploy/CI holes |

## 12. Stale documentation

Treat as historical unless re-verified: `docs/architecture/*` ship-gate files (April 2026), `docs/product/ios-client-readiness.md`, `docs/architecture/worker-queue-evaluation.md`, README route lists, `docs/api/README.md` (omits auth, Canvas, Google, study-flows). `docs/FUNCTIONALITY.md` on PR #1 is largely accurate for this SHA; this audit adds current CI logs, the pytest console-script root cause, and the Playwright/ubuntu26.04 e2e failure.

## 13. Independent verification of review findings

Verified against baseline `9d02363` source in this amendment pass. No live API exploit was executed.

| ID | Verdict | Evidence |
| --- | --- | --- |
| SEC-NEW-01 | **Confirmed as a source-level risk** | Access tokens (`auth_passwords.py`) carry `sub`/`iat`/`exp` and no purpose. Bearer decode (`deps.py`) requires those claims only and does not check purpose, issuer, or audience unless those settings are set. Canvas/Google OAuth state JWTs include `purpose`, `sub`, `iat`, `exp` and fall back to `AUTH_JWT_SECRET` when `INTEGRATIONS_SECRET` is empty (`canvas_oauth.py`, `google_oauth.py`). Compose defaults `INTEGRATIONS_SECRET` to empty. A local claim-rule check showed an OAuth-state JWT satisfies the access-token required claims when the secrets match. OAuth state is not stored as single-use. Full HTTP acceptance against a live user row was not executed in this docs pass. |
| SEC-NEW-02 | **Confirmed** | `normalize_canvas_base_url` allows `http` and `https` and does not allowlist institutions. `CanvasClient` follows redirects. Pagination follows `Link` next URLs with Canvas credentials. `download_bytes` GETs a caller-supplied URL and forwards Canvas auth headers. |
| SEC-NEW-03 | **Confirmed; stronger than the original audit** | Rate-limit identity uses raw `Authorization` or `X-User-Id` before authentication. Redis errors fail open. Login/register/AI/ingest share the same generic limiter. |
| SEC-NEW-04 | **Confirmed as unverified isolation, not as a demonstrated escape** | `llm.py` instructs the agent not to edit files, run shell, or call tools, and sets a separate cwd. That is not evidence of enforced filesystem, tool, network, env, or tenant isolation. No sandbox escape was reproduced here. |
| SEC-NEW-05 | **Confirmed** | Browser `getApiHeaders` falls back to `NEXT_PUBLIC_API_BEARER_TOKEN` / `NEXT_PUBLIC_DEV_BEARER_TOKEN`. Server path uses `API_BEARER_TOKEN` / `DEV_BEARER_TOKEN`. |
| SEC-NEW-06 | **Confirmed** | `apps/web/Dockerfile` copies manifests but not `pnpm-lock.yaml` and runs `pnpm install --frozen-lockfile=false`. CI `pnpm install` is also unfrozen. Lockfile currently resolves Playwright 1.59.1. |
| SEC-NEW-07 | **Confirmed** | Lightsail remote script runs `curl .../backend/health \|\| true` then `echo DEPLOY_OK`. SSH/SCP use `StrictHostKeyChecking=no`. Deploy script containing `__JWT_SECRET__` is copied to `/tmp/studyflows-remote-deploy.sh`. |

Audit corrections accepted:

- S3 is not an empty stub: put/delete are implemented; retrieval and dependency packaging are not.
- `infra/aws/last-deploy.json` as written by the script stores account, region, instance, IP, CloudFront ids, and public origins. It does **not** store JWT secrets or DB passwords. The original audit overstated that file as secret-bearing. It should still stay out of git because it is environment-specific. The file is not currently gitignored.
- Secret-bearing temporary deploy scripts and disabled SSH host verification are separate risks.
- Secret regeneration is confirmed code behavior and is **not** established as the cause of the observed TestFlight failure.

No review finding in SEC-NEW-01…07 or §4.5–4.6 was rejected. Nuance: SEC-NEW-01 is confirmed at the claim/key-sharing level; a live endpoint reproduction is still required in WP-P0-AUTH-02A. SEC-NEW-04 requires isolation verification, not an immediate Cursor replacement.

## 14. Architectural constraints for later work

- Evolve the modular monolith; do not rebuild the stack.
- `study_flows.course_id` NOT NULL blocks nonacademic paths until Learning Paths exist.
- Client-owned StudyFlow JSON and localStorage templates conflict with spec §61.
- Calendar items are tasks, not work sessions.
- AI is Cursor-agent-centric.
- iPad is a remote WebView; auth bugs present as “app is broken” rather than “please sign in”.
- Single-node local disk is acceptable for private beta only after backups and auth recovery work.
