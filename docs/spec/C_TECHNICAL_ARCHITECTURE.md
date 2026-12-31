# C. Master technical architecture

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§59–62, 41–44, 91  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md), [`ADDENDUM_002.md`](ADDENDUM_002.md)  
**Baseline:** `9d02363`  
**Architecture decision:** modular monolith — owner-approved with amendments

## 1. Target shape

Keep:

- Next.js web + Capacitor iOS shell
- FastAPI API
- Python worker
- PostgreSQL
- Redis

Do not introduce Kubernetes, microservices, a dedicated graph database, or a dedicated vector database unless measured need appears (spec §91).

Evolve backend packages toward domain modules with explicit interfaces:

| Domain | Owns | Current home |
| --- | --- | --- |
| Authentication / accounts | users, credentials, sessions (future) | `routes/auth.py`, `deps.py` |
| Learning Paths | paths, objectives, course compatibility | `courses` today |
| Method registry / templates | method defs, templates, versions | client `studyflow-actions.ts` |
| StudyFlow execution | runs, method instances, gates | `study_flows*` + client JSON |
| Assessments | attempts, rubrics | study-flow score + Study Lab artifacts |
| Learner state / retention | concept/skill state, review schedule | missing |
| Knowledge graph | concepts, relationships | missing |
| Calendar / scheduling | tasks, events, sessions, proposals, versions | `tasks`, `planner` |
| Resources / notes | files, chunks, notebooks | existing |
| Integrations | Canvas, Drive, future calendars | existing Canvas/Drive |
| AI orchestration | provider routing, tools, budgets | `app/ai/*` Cursor SDK |
| Billing / entitlements | later | missing |
| Observability | telemetry, audit | partial |

Frontend: decompose 1,300–1,600 line pages (`study-flows`, `calendar`) without changing behavior first.

## 2. Data ownership

**Server-authoritative (spec §61):** Learning Paths, templates and versions, progress, assessments, mastery, retention, calendar, schedule versions, notes, resources, entitlements.

**Local only:** UI prefs, caches, offline queues, unsaved drafts.

Current conflicts: JWT, StudyFlow templates, bookmarks, theme, speech prefs, and text-predict models live in `localStorage`. Theme/speech may stay local. Templates, bookmarks, and session tokens need a server or secure-native plan.

## 3. Proposed data evolution (not a create-all-tables order)

Reuse:

- `users`, `courses` (academic compatibility), `tasks` (evolve toward tasks + work sessions), `resources`, notes, jobs, credentials.

Add when the corresponding work package is approved:

- `learning_paths` (+ link table to courses)
- method registry + template + version tables
- `studyflow_runs` generalization (path-scoped, not only course-scoped)
- `learning_events`
- learner concept/skill state
- calendar proposals/versions/locks
- `sessions` / refresh tokens

Keep graph and learner-state tables relational. JSON columns remain acceptable for method config until query patterns demand otherwise.

## 4. Interfaces

### 4.1 HTTP

Maintain FastAPI + Pydantic. New contracts for paths, registry, templates, execution, events, calendar intent/generate/validate/approve/rollback.

Rules already in `docs/api/README.md` still apply: `get_current_user`, ownership, schemas, tests.

### 4.2 Internal

- StudyFlow engine calls method handlers; handlers do not own navigation.
- Scheduler is a pure function of structured constraints; LLM is outside the solver.
- Learning engine emits scheduling requirements; calendar never writes mastery.
- AI orchestration never receives DB superuser credentials or raw integration secrets.

### 4.3 Worker

Keep Postgres-claimed jobs. New job types later: syllabus extract, schedule generate, embedding backfill. Do not move authoritative calendar commits into the worker without a transaction and proposal id.

## 5. Security boundaries

```
[Untrusted] uploads, Canvas HTML, notes, LLM output, NL calendar text, OAuth callbacks
     |
     v
[API authn] access token with explicit purpose; OAuth state is not an access token
[API authz] user_id on every owned row; no shared production bearer identity
     |
     +--> [AI] retrieved chunks + enforced tool/filesystem/network/tenant/cost limits
     +--> [Integrations] allowlisted HTTPS destinations; credentials not forwarded off-origin
     +--> [Storage] local now; S3 only when read path works
[DB/Redis] private network, authenticated DB roles
[iOS] remote WebView = full app origin; native plugins least privilege
```

Trust-boundary rules:

- Access-token signing, OAuth-state authentication, and integration encryption use separate keys.
- Access tokens require an explicit purpose claim. OAuth state is single-use, expiring, and rejected at protected API endpoints.
- Every user-facing private-data request is authenticated as the requesting user. Shared `NEXT_PUBLIC_*` or server bearer fallbacks are prohibited in production.
- Canvas/Google outbound calls use HTTPS in production, destination allowlists, redirect checks, and no credential forwarding to unauthorized origins.
- Rate-limit identity is taken from authenticated user or trusted network signals, not spoofable headers alone. Auth and AI endpoints fail closed if the limiter is unavailable.
- Cursor remains an adapter only after isolation and cost controls are demonstrated.

Auth target: short-lived access token + refresh/session revoke + secure storage before Gate 0C. Until then, boot-time `/auth/me` is mandatory, and `localStorage` is a temporary controlled-remediation exception only.

## 6. AI architecture

Current: Cursor SDK agent as the only chat/generation backend; OpenAI optional for embeddings.

Target (spec §41–42):

1. Intent / structured extraction
2. Retrieval
3. Deterministic tools (SymPy later, solver, rubric checks)
4. Model call with schema validation
5. Citation check
6. Usage log

Cursor can remain a provider adapter. Do not add a multi-agent mesh.

Adopted first-party direction: [`ADDENDUM_002.md`](ADDENDUM_002.md) (OD-21). SFAI-001…012 are approved requirements and are not implemented. Deterministic calendar and assessment paths must work with every external model disabled. Learned models may suggest only. Adoption does not authorize AI implementation.

Treat retrieved document text as data, not instructions. Current Ask path concatenates chunk text into the user prompt with no injection delimiter policy.

## 7. Scheduling architecture

```
NL request
  -> intent parser (LLM)
  -> structured constraints + validation
  -> context (calendar, locks, paths, availability)
  -> optimizer (OR-Tools CP-SAT proposed)
  -> independent validator
  -> rank alternatives
  -> explanation (LLM)
  -> user approval
  -> transactional commit against referenced calendar version
```

Solver must run in unit tests with LLM disabled.

## 8. Learning architecture

Six-stage engine is user-facing. Internal services:

- Acquisition support: explanations, representations, worked examples
- Competence support: practice, gates, assistance fading
- Retention support: review schedule

These services feed the six stages; they are not separate products.

## 9. Deployment architecture

Private beta may stay single-node if:

- secrets persist
- Postgres/Redis are not public
- TLS terminates at a known origin
- backups restore
- object storage is either unused or complete

Current deploy story is split: Lightsail script, sslip.io TestFlight URL, CloudFront comments, Cloudflare docs. Selected production origin is `mystudyflow.app` after TAMU OpenDNS unblock and validation of certificates, API routing, OAuth callbacks, and TestFlight. Until then keep sslip.io and the TestFlight origin guard. Architecture still requires stable secrets before beta expansion.

iOS remains Capacitor remote WebView until a native rewrite is justified (spec §91).

## 10. Cross-cutting UX architecture

Proposed IA (owner verification): Today, Calendar, Learning Paths, Study, Library, Insights. Courses live under Learning Paths. Settings move off the dashboard.

Learning workspace: three panes on iPad, stacked on phone. Agent dock remains optional, not the only execution surface.

## 11. Migration posture

Additive migrations, dual-read where needed, no destructive course deletion. Details in [`D_LEARNING_PATH_MIGRATION.md`](D_LEARNING_PATH_MIGRATION.md).
