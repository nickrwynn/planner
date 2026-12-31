# StudyFlows functionality write-up

This document describes **what the code actually implements** as of `main` at commit `9d02363` (iOS build 22). It is written so an outside reviewer can jump from a claim to a file. Product docs under `docs/` are cited only when they help; several of those docs are stale relative to the code.

**Repo:** `https://github.com/nickrwynn/planner`  
**Product name:** StudyFlows  
**iOS bundle id:** `com.studyflows.app`  
**iOS marketing version / build:** `1.0` / `22` (`apps/web/ios/App/App.xcodeproj/project.pbxproj`)

---

## 1. Product overview

StudyFlows is a student academic organizer. A signed-in user keeps courses, due work, uploaded or synced readings, notebooks, and a per-course study loop that turns highlighted passages into comments, summaries, flashcards, quizzes, and sample problems.

The current product is aimed at **college students**, with a strong Texas A&M / Canvas default (`CANVAS_DEFAULT_BASE_URL=https://canvas.tamu.edu`, `apps/web/lib/canvas-school.ts`). Manual courses exist so Blackboard, Brightspace, or other LMS classes can still be used without sync.

Clients:

- Next.js web app (`apps/web`), also installable as a PWA.
- Capacitor iOS/iPad shell that loads the **hosted** web app over HTTPS, plus native plugins for Canvas login, handwriting, and text assist.

Backend:

- FastAPI (`apps/api`)
- Python worker (`apps/worker`) that indexes uploaded/synced files
- Postgres 16 + Redis 7 via Docker Compose

This is a working MVP with several production-hardening pieces (JWT auth, ownership checks, job leases, dead-letter jobs, rate limiting). It is not a finished multi-tenant SaaS.

---

## 2. Who it is for, and the main loop

Typical student loop, as implemented:

1. Create an account (`/auth/register`) or sign in (`/auth/login`).
2. Connect Canvas (iPad session capture, pasted cookie, OAuth, QR, or PAT) and sync, **or** add a course manually.
3. Upload PDFs/images/text, scan pages into a searchable PDF, or import from Google Drive.
4. Open a course → StudyFlows, attach a reading, highlight a passage, run a study sequence.
5. Save notes, schedule the excerpt on the calendar, ask the right-hand agent pane.

Primary navigation (`apps/web/components/AppNav.tsx`) is **Dashboard**, **Courses**, **Calendar**, plus a sidebar list of in-progress StudyFlows. Older global pages still exist and are reachable by URL: `/tasks`, `/resources`, `/notebooks`, `/notes`, `/search`, `/study-lab`. They are **not** in the primary nav.

---

## 3. User-facing features

### 3.1 Auth and account

| Capability | Status | Where |
|---|---|---|
| Email + password register/login | Implemented | `apps/web/app/login/login-form.tsx`, `apps/api/app/api/routes/auth.py` |
| JWT stored in `localStorage` (`aos_access_token`) | Implemented | `apps/web/lib/auth.ts` |
| Sign out (client-side token clear) | Implemented | `apps/web/components/AppNav.tsx` |
| Password reset / email verify / MFA | **Not implemented** | — |
| Server-side session revoke | **Not implemented** | JWT TTL default 720 hours |

In bearer mode the app shell shows the login form until a token exists (`apps/web/components/app-shell.tsx`). `/oauth/done` is public so Google OAuth popups never hit the login wall (`apps/web/app/oauth/done/page.tsx`).

Register can **claim** an existing user row whose `password_hash` is still null (seed/dev accounts) (`apps/api/app/api/routes/auth.py`).

### 3.2 Dashboard

`apps/web/app/page.tsx`:

- Canvas connect panel
- Theme preset picker
- Read-aloud voice + speed (Web Speech API, `apps/web/lib/speech.ts`)
- Stack health (`GET /health`)
- Course / open-task / resource counts
- Suggested next task (`GET /planner/next`)
- Upcoming tasks (`GET /planner/upcoming`)
- Failed indexing list

### 3.3 Courses

`apps/web/app/courses/page.tsx`:

- List, create, rename, delete courses
- Canvas badge vs Manual badge
- Points the user to Dashboard for Canvas connect

Course overview `apps/web/app/courses/[id]/page.tsx` links to Resources, Notebooks, Tasks, StudyFlows, Study Lab, and shows a **completion percentage** from `GET /courses/{id}/grade-summary`. That “grade” is weighted **task completion**, not Canvas gradebook scores (`apps/api/app/services/courses.py`).

`CourseSubnav` currently only shows back-link + course name (`apps/web/components/CourseSubnav.tsx`). Section switching is via the overview cards.

### 3.4 Calendar / planner

`apps/web/app/calendar/page.tsx` is the main planner UI. Tasks can be personal (`course_id` nullable, migration `0021`).

Planner kinds stored in `tasks.logistics_json.kind`:

- `event`, `todo`, `homework`, `reading`, `note`, `focus`, `studyflow`

Todo difficulty bands: red / yellow / green. Month grid colors events by **explicit** difficulty; imported Canvas work stays uncolored unless rated (`ratedDifficulty`). Done items get an `is-done` class.

Also:

- Custom planner labels (`planner_labels` table, `GET/POST/DELETE /planner/labels`)
- Catalog picker that can attach a notebook or resource to a day item
- StudyFlows can create a calendar task from an excerpt (`scheduleOnCalendar` in the study-flows page)

Backend “what next” scoring is deterministic: overdue, due soon, weight, estimated minutes (`apps/api/app/services/planner.py`).

### 3.5 Course tasks

`apps/web/app/courses/[id]/tasks/page.tsx`:

- CRUD tasks with type, due date, problems, description, purpose
- Shows Canvas logistics (points, unlock/lock, html_url, attempts)
- Recurring due-date rules stored on `courses.grading_schema_json.due_schedule_rules` (`apps/web/lib/due-schedule.ts`)

Global `/tasks` still exists (`apps/web/app/tasks/page.tsx`) as a simpler course-scoped list.

### 3.6 Resources, upload, scan, Drive

Course resources page: `apps/web/app/courses/[id]/resources/page.tsx`.

Implemented:

- Single upload and batch upload (`POST /resources/upload`, `POST /resources/upload-batch`)
- Allowed types: PDF, plain/markdown/text, PNG/JPEG/WebP/GIF (`apps/api/app/api/routes/resources.py`)
- 20 MB cap
- Document scan: camera/library photos → JPEG pages → client-built PDF with **invisible Tesseract.js OCR text** so pdf.js can select it (`apps/web/components/document-scan.tsx`, `apps/web/lib/scan-to-pdf.ts`, `apps/web/lib/scan-ocr.ts`)
- Google Drive connect / search / import / disconnect
- Grouping by Canvas module metadata
- Nested child resources (`parent_resource_id`) so Canvas page attachments sit under the page
- Send resource to notes (`POST /resources/{id}/send-to-notes`)
- Reindex

Resource detail `/resources/[id]` shows jobs and chunk previews (`apps/web/app/resources/[id]/page.tsx`).

**Google Calendar is not implemented.** Google OAuth is Drive-only (`drive.readonly` default).

### 3.7 Canvas LMS

Connect UI: `apps/web/components/canvas-connect-panel.tsx` on the Dashboard.

Connection modes that exist in code:

| Mode | How | Notes |
|---|---|---|
| Native iPad sign-in | `CanvasLogin` plugin captures `canvas_session` | Preferred path; NetID/Duo in a WKWebView |
| Pasted session cookie | `POST /integrations/canvas/session` | Web fallback |
| OAuth developer key | `/integrations/canvas/oauth/start` + callback | Needs school-issued client id/secret |
| Mobile QR login URL | `POST /integrations/canvas/oauth/qr` | Uses Canvas SSO `mobile_verify` to obtain client credentials |
| Personal access token | `PUT /integrations/canvas` | Advanced |

Sync (`POST /integrations/canvas/sync`, `apps/api/app/services/canvas_sync.py`) upserts:

- Active courses
- Assignments → tasks
- Syllabus body → text resource
- Course files when the student can list them
- Modules and module items (files, pages, assignment/quiz/link items)
- Embedded PDFs/media extracted from page HTML
- Section notebooks for module/assignment groupings

Student file listing often 403s; sync falls back to modules. Thin Canvas page stubs (filename-only) can be repaired/promoted to the embedded PDF. Duplicate Canvas resources are collapsed by content hash / module item.

**Not synced:** Canvas gradebook, discussions as first-class objects, announcements, calendar events as a separate feed, Gradescope.

### 3.8 StudyFlows (signature study loop)

Page: `apps/web/app/courses/[id]/study-flows/page.tsx` (~1600 lines).

User can:

- Ensure a per-course flow (`GET /study-flows/by-course/{id}`)
- Attach a course resource
- Read PDFs in pdf.js (`apps/web/components/pdf-reader.tsx`) with text selection / long-press menu
- Jump by detected chapter/section (`GET /resources/{id}/sections`)
- Find text in the indexed resource
- Highlight a passage → create an excerpt
- Run a customizable step sequence
- Write on notebook paper with Pencil vs finger (`apps/web/components/study-notebook.tsx`)
- See a horizontal flow track and effort card (`study-flow-stepper.tsx`, `study-metrics.tsx`)
- Save step output into a notebook (`POST /study-flows/runs/{id}/save-note`)
- Schedule the excerpt on the calendar
- Bookmark place in the book (also mirrored in `localStorage`)

Default template (`apps/web/lib/studyflow-actions.ts`):

1. Comment  
2. Sample problem  
3. Summarize  
4. Flashcards  
5. Hide, recall & summarize  
6. Quiz (**gate**; fail policy `restart_sequence`)

Other actions: Ask Cursor, Read aloud.

Effort model:

- Per-step timer, capped at 30 minutes per stretch so overnight idle time does not poison ratings
- Auto difficulty from time vs expected seconds, retries, and scores
- Manual Easy/Medium/Hard overrides auto
- Mastery % from quiz/recall; comprehension % from summary scoring
- History of earlier attempts is kept across restarts

Excerpt/progress state is persisted on the run as `progress_json.studyflow_v2` via `POST /study-flows/runs/{id}/advance`. Flow **templates** are also stored in `localStorage` (`studyflow_template:{courseId}`).

Backend study-flow tables still have a simpler default step key list (`read`, `highlight_ask`, `summarize`, `review` in `apps/api/app/schemas/study_flow.py`). The **rich excerpt UI lives mostly in the client**, with the server storing the JSON blob and scoring summaries by token overlap (`apps/api/app/services/study_flows.py`). Summary scoring is **not** an LLM.

### 3.9 Book / PDF reading and chapter detection

- Reader: pdf.js 4.10, worker at `/pdf.worker.min.mjs` (`apps/web/public/pdf.worker.min.mjs`)
- Bytes fetched with auth via `GET /resources/{id}/content` (local files only; S3 returns 501)
- Chapter/section detection is regex over indexed chunk text: TOC lines, `Chapter N`, bare numbered chapters, body section headers (`apps/api/app/services/resource_sections.py`). Recent commit handles contents lists **without page numbers**.
- Detection is heuristic. Unusual textbook layouts can miss or invent sections.

Server PDF parse uses `pypdf` text extraction only (`apps/api/app/parsing/pdf.py`). Image-only scanned PDFs uploaded as PDF are **not** OCR’d by the worker unless they already contain a text layer (the in-app scanner adds one client-side).

### 3.10 Notes and notebooks

Implemented pages:

- `/notebooks`, `/notebooks/[id]`
- `/courses/[id]/notebooks`
- `/notes` — document/page editor

Notes model: notebook → documents → pages. Page text is stored as `extracted_text`; writes use field `text`. Saving a page creates/updates a synthetic `note_page` resource and chunks so notes appear in search/Ask (`apps/api/app/services/notes.py`).

`/notes` handwriting is explicitly **minimal save/load only**: strokes go into `page_data_json`, with **no recognition** on that page (`apps/web/app/notes/page.tsx`). The modern pen experience is the StudyFlows notebook paper.

StudyFlows and Canvas sync also create notebooks automatically.

### 3.11 Handwriting, pen input, recognition engines

Recognition order (`apps/web/lib/handwriting-recognize.ts`):

1. **On-device math → LaTeX** (iPad): Vision character boxes + bar segmentation + layout parser (`apps/web/lib/math/*`, `HandwritingPlugin.recognizeSymbols`)
2. **Apple Vision** text (`HandwritingPlugin.recognize`)
3. **Cloud** `POST /ai/handwriting` via Cursor agent with attached PNG, if `CURSOR_API_KEY` is set
4. **Tesseract.js** in the browser, last resort, text mode only, and only when native Vision is unavailable

UI surfaces:

- Study notebook paper: Pencil inks, finger types; keyboard stays down until a finger tap (`study-notebook.tsx`)
- Global pen sheet that inserts recognized text into the focused field (`pen-keyboard-bridge.tsx`, `ink-pad.tsx`)
- Ink diagnostics overlay (`ink-diagnostics.tsx`)

Input mode (`auto` / `pen` / `keyboard`) is stored in `localStorage`.

### 3.12 Text completion and spell assist

`SmartTextArea` (`apps/web/components/smart-textarea.tsx`) suggests completions:

1. Apple `UITextChecker` via `TextAssist` plugin (native only)
2. Local phrase model learned from the user’s notes (`apps/web/lib/text-predict.ts`, `localStorage`)
3. Cloud `POST /ai/complete` as backup (Cursor), 9s timeout

Accept with Tab, or tap-to-accept on iPad.

### 3.13 Study Lab

Two UIs:

- Course: `apps/web/app/courses/[id]/study-lab/page.tsx` — pick resources and textbook sections, generate artifacts
- Global: `apps/web/app/study-lab/page.tsx` — pick course + resources

Artifact types: summary, flashcards, quiz, sample problems. Stored in `study_artifacts`. Generation requires Cursor (`apps/api/app/ai/study_lab.py`). Artifacts can be viewed, patched, regenerated, exported (`/ai/artifacts…`).

### 3.14 Ask / agent pane

Always-on right dock (`apps/web/components/agent-dock.tsx`, `AgentPane.tsx`):

- Course or global scope
- Optional resource checkboxes
- Conversation history
- Citations linking to `/resources/{id}`

`POST /ai/ask` retrieves chunks, optionally fetches a Wikipedia summary for definition-like questions (`apps/api/app/ai/web_lookup.py`), then calls Cursor. Without a key it returns source snippets.

### 3.15 Search

`/search` calls `GET /search`. Default ranking is keyword (`ILIKE` + hybrid helper). Optional embeddings (`EMBEDDINGS_PROVIDER=openai` or `sentence-transformers`) add vector scores. Vectors are stored as **JSON arrays** on `resource_chunks.embedding`, not pgvector (`docs/architecture/pgvector-feasibility.md` is a proposal).

Search only returns resources with `index_status=done` and `lifecycle_state=searchable`.

### 3.16 Theming and PWA

Themes (`apps/web/lib/theme.ts`): Default, Warm, Focus, High contrast, Dark (VS Code). Stored in `localStorage` as `app_theme`. Token CSS lives in `apps/web/app/globals.css`.

PWA: `apps/web/app/manifest.ts`, generated icons. Install hint component is **disabled** (`apps/web/components/pwa-install-hint.tsx` returns null). Docs still describe homescreen beta (`docs/product/pwa-homescreen-beta.md`).

### 3.17 Speech

Read-aloud uses `speechSynthesis`. Dashboard stores preferred voice and rate. Info.plist declares microphone use, but **no speech-recognition / getUserMedia path exists in the web or Swift code**. Treat the microphone string as unused/aspirational.

---

## 4. Architecture

```
[Browser / iPad WKWebView]
        |  HTTPS
        v
[Next.js web :3000] --rewrite /backend/*--> [FastAPI :8000]
                                                |
                         +----------------------+----------------------+
                         v                      v                      v
                   [Postgres 16]           [Redis 7]            [local disk /data/uploads]
                                                ^
                                                |
                                         [worker BLPOP / DB claim]
```

| Piece | Path | Role |
|---|---|---|
| Web | `apps/web` | Next.js 14 App Router, Capacitor config, iOS project |
| API | `apps/api` | Domain API, auth, integrations, AI, enqueue jobs |
| Worker | `apps/worker` | Claims parse jobs, runs `app.indexing.pipeline.index_resource` |
| Packages | `packages/` | **Empty placeholder** (`packages/README.md`) |
| Infra | `infra/postgres/pg_hba.conf` | Postgres HBA only in-repo |
| Compose | `docker-compose.yml` | postgres, redis, api, worker, web |

The worker image copies API code and imports `app.*`. Compose bind-mounts sources for live reload.

Same-origin API: browser calls `/backend/...`; Next rewrites to the API (`apps/web/next.config.mjs`). Needed for iPad/PWA HTTPS.

### External services

| Service | Used for | Config names |
|---|---|---|
| Canvas LMS API | Courses, assignments, modules, files, pages | `CANVAS_*` |
| Google Drive API | File list/import | `GOOGLE_OAUTH_*` |
| Cursor SDK (`cursor-sdk`) | Ask, Study Lab, handwriting, completion | `CURSOR_API_KEY`, `CURSOR_MODEL`, `CURSOR_OPTIMIZE_FOR`, `CURSOR_AGENT_CWD` |
| OpenAI embeddings | Optional semantic search | `OPENAI_API_KEY`, `OPENAI_EMBEDDINGS_MODEL` |
| sentence-transformers | Optional local embeddings | `SENTENCE_TRANSFORMERS_MODEL` (deps **not** in default requirements) |
| Wikipedia REST | Optional Ask background | no key |
| Tesseract | Server OCR for images; browser OCR for scans | system package in Dockerfiles |
| Apple Vision / UITextChecker | On-device handwriting and completion | iOS only |
| AWS Lightsail + CloudFront | Documented/scripted host | `scripts/aws-lightsail-up.ps1` |
| Cloudflare Tunnel | Documented alternate host | `docs/product/studyflows-cloudflare-domain-setup.md` |

AI “models”: Cursor Auto (`auto`) or Teams router (`auto-smart`). There is no direct OpenAI chat completion path; OpenAI is embeddings-only.

---

## 5. Data model

SQLAlchemy models: `apps/api/app/models/`. Migrations: `apps/api/alembic/versions/0001`–`0025`.

| Table | Purpose |
|---|---|
| `users` | email, name, password_hash |
| `courses` | user-owned; optional Canvas `source_type`/`source_ref`; `grading_schema_json` also holds due-schedule rules |
| `tasks` | status `todo`/`in_progress`/`done`; optional course; `logistics_json` for planner/Canvas extras |
| `resources` | files; parse/ocr/index/lifecycle; optional `parent_resource_id` |
| `resource_chunks` | indexed text + optional JSON embedding |
| `resource_lifecycle_events` | audit trail |
| `background_jobs` | parse jobs with claim token + lease |
| `dead_letter_jobs` | failed jobs, replayable |
| `notebooks` | optional course + parent |
| `note_documents` / `note_pages` | notes; pages link to a synthetic resource |
| `study_flows` / `study_flow_runs` / `study_flow_steps` | per-course flow + run progress JSON |
| `study_artifacts` | generated study materials |
| `ai_conversations` / `ai_messages` | Ask history + citations |
| `ai_usage_logs` | endpoint/provider/latency metadata |
| `integration_credentials` | one row per user+provider (`canvas`, `google_drive`); encrypted token blob |
| `planner_labels` | custom calendar types |

Ownership is `user_id` on nearly every table. API handlers go through `get_current_user` and then filter by that user.

---

## 6. Auth and security model

### Modes

- `AUTH_MODE=bearer` (default in `env.example` and production): `Authorization: Bearer <jwt>` with `sub`, `exp`, `iat`. Optional issuer/audience.
- `AUTH_MODE=dev`: `X-User-Id` or first user, and auto-creates `dev@example.com` if the table is empty (`apps/api/app/api/deps.py`).

Production profile (`APP_ENV=production` or `APP_RUNTIME_PROFILE=prod`) refuses to start unless bearer mode, JWT secret ≥32 chars and not a known weak marker, explicit CORS allowlist, and rate limiting on (`apps/api/app/main.py`).

Passwords: PBKDF2-SHA256, 260000 rounds (`apps/api/app/services/auth_passwords.py`).

JWT: HS256, default 30-day TTL. No refresh token. Logout is client-only.

### Integration secrets

Canvas/Google tokens encrypted at rest with a custom HMAC-SHA256 stream cipher (`apps/api/app/services/secret_crypto.py`), keyed from `INTEGRATIONS_SECRET` or `AUTH_JWT_SECRET`. Comment in code: “solo/dev”.

OAuth `state` is a short-lived HS256 JWT.

### Other controls

- Redis fixed-window rate limit, default 120 req / 60s / principal / path. **Fails open** if Redis errors (`apps/api/app/api/middleware/rate_limit.py`).
- CORS allowlist.
- Next CSP allows `'unsafe-inline'` scripts so the App Router can hydrate (`apps/web/next.config.mjs`).
- Upload MIME allowlist and size cap.
- Local storage path escape check (`apps/api/app/services/storage/local_fs.py`).

### Security issues a reviewer should treat as real

1. JWT in `localStorage` (XSS → account takeover). CSP still allows inline scripts.
2. Canvas **session cookie** stored and reused as an API credential. Session auth is a TAMU/Duo workaround, not a durable OAuth grant.
3. QR login calls Canvas `mobile_verify` and uses returned **client_id/client_secret**. That is unofficial mobile-app impersonation and may violate Canvas terms.
4. Custom token encryption is not a standard AEAD library.
5. `docker-compose.yml` publishes Postgres and Redis ports to the host.
6. `infra/postgres/pg_hba.conf` is `trust` for all hosts — fine only on a private Docker network.
7. Register can claim passwordless accounts by email.
8. Rate limiter fail-open.
9. Dead-letter replay is available to any authenticated owner of the job, with no separate admin role.
10. iPad app is a remote WebView: XSS or a compromised host is full app compromise. Native plugins can read Canvas cookies from the login WebView.

---

## 7. Background jobs and indexing

Queue name: `queue:parse_resource`. Payload JSON `{job_id, resource_id}` (`apps/api/app/workers/queue.py`, `apps/worker/worker/main.py`).

Worker loop:

- Redis `BLPOP` is a **wake signal**
- Actual work is claimed from Postgres with a lease (`WORKER_LEASE_SECONDS`, default 90)
- Heartbeat thread renews the lease
- Expired running jobs are recovered
- Failures retry up to `WORKER_MAX_PARSE_ATTEMPTS` (default 3) with backoff, then dead-letter
- Optional webhook `JOB_WEBHOOK_URL`
- Optional failure injection `WORKER_FAILURE_INJECTION_RESOURCE_IDS`

Indexing (`apps/api/app/indexing/pipeline.py`):

- PDF → per-page text → 1200-char chunks with 200 overlap
- Images → Tesseract OCR
- Text → read file
- Other MIME → skipped
- Optional embeddings after chunks exist

Note pages skip the worker and index synchronously.

API job diagnostics: `GET /jobs/{id}`, `/diagnostics`, `/jobs/dead-letter`, replay. **No web UI** for dead-letter operations.

`docs/architecture/worker-queue-evaluation.md` still says there is no DLQ; the code now has one. Treat that doc as stale.

---

## 8. API surface (implemented routes)

Auth: `/auth/register`, `/auth/login`, `/auth/me`  
Courses: CRUD + grade-summary  
Tasks: list/create/get/patch/delete; course task list  
Planner: `/planner/next`, `/upcoming`, labels  
Resources: list/create/upload/batch, jobs, chunks, sections, content, send-to-notes, diagnostics, reindex, delete  
Jobs: get, diagnostics, dead-letter list/replay  
Notebooks / notes: CRUD as in README, plus page indexing  
Search: `GET /search`  
AI: conversations, ask, status, complete, handwriting, artifacts, summaries, flashcards, quizzes, sample-problems  
Study flows: in-progress, ensure, by-course, attach, advance, score, save-note  
Canvas: status, PAT put, session, OAuth start/callback, QR, sync  
Google: status, OAuth start/callback, disconnect, files, import  
Health: `GET /health`

OpenAPI is whatever FastAPI generates; there is no separate public API product.

---

## 9. iOS / TestFlight

Capacitor 8 app (`apps/web/capacitor.config.ts`):

- `appId`: `com.studyflows.app`
- Loads **remote** `server.url` (default `https://54.174.177.206.sslip.io`, overridden by `CAP_SERVER_URL`)
- Comment in config: `mystudyflow.app` is blocked on TAMU OpenDNS

Native plugins registered in `BridgeViewController`:

- `CanvasLoginPlugin` — WKWebView login, poll `/api/v1/users/self`, return `canvas_session`
- `HandwritingPlugin` — Vision text + symbol boxes
- `TextAssistPlugin` — completions and spell guesses

Also uses `@capacitor/browser` for Google OAuth.

CI: `.github/workflows/ios-testflight.yml`

- Trigger: `workflow_dispatch` or tag `ios-v*`
- macOS runner, manual signing, upload via `xcrun altool`
- Hardcoded provisioning profile UUID and name `StudyFlows App Store`
- After `cap sync`, rewrites storyboard to `BridgeViewController` and forces `server.url`
- Rejects `mystudyflow.app` in `CAP_SERVER_URL`

Secrets **names** only: `APPLE_TEAM_ID`, `APPSTORE_CONNECT_KEY_ID`, `APPSTORE_CONNECT_ISSUER_ID`, `APPSTORE_CONNECT_API_KEY_BASE64`, `IOS_CERTIFICATE_P12_BASE64`, `IOS_CERTIFICATE_PASSWORD`, `IOS_PROVISIONING_PROFILE_BASE64`, `CAP_SERVER_URL`.

Playbooks: `docs/product/ipad-testflight-linux-playbook.md`, secrets checklist, signing checklist. `docs/product/ios-client-readiness.md` is **stale** (still describes a deferred native client).

---

## 10. Deployment

Local: `make up` with `env.example`. Prod profile runs `next start` / uvicorn without reload.

Hosted path in **code/scripts**:

- `scripts/aws-lightsail-up.ps1` creates/reuses a Lightsail Ubuntu instance, clones `https://github.com/nickrwynn/planner.git`, writes `/opt/studyflows/.env`, `docker compose up`, migrates, runs Caddy on :80, then creates a CloudFront distribution and patches origin URLs.
- The script references `infra/aws/user-data.sh` and writes `infra/aws/last-deploy.json`. **`infra/aws/` is not in this repository.** The Lightsail script cannot succeed from a clean clone without those missing files.
- TestFlight workflow currently points at an sslip.io IP, not the CloudFront URL the script would emit. Deployment story is split across script, workflow, and docs.

Alternate documented hosts (docs, not the current TestFlight default):

- Cloudflare Tunnel to `app.mystudyflow.app` (`docs/product/studyflows-cloudflare-domain-setup.md`)
- PWA homescreen tunnel (`scripts/pwa-homescreen-beta.sh`)

Storage default is local disk (`STORAGE_BACKEND=local`). S3 backend can `put_bytes` if `boto3` is installed, but:

- `boto3` is **not** in `apps/api/requirements.txt`
- `GET /resources/{id}/content` returns **501** for `s3://` paths

Compose publishes Postgres/Redis ports; production runbook assumes a single-node private beta (`docs/architecture/production-runbook.md`).

---

## 11. Config / env var names

Never commit values. Names that appear in `env.example`, Compose, Settings, worker, or CI:

**Data stores:** `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT`, `REDIS_PORT`, `DATABASE_URL`, `REDIS_URL`

**Runtime:** `APP_ENV`, `APP_RUNTIME_PROFILE`, `API_PORT`, `WEB_PORT`, `CORS_ORIGINS`

**Storage:** `STORAGE_ROOT`, `STORAGE_BACKEND`, `S3_BUCKET`, `S3_REGION`, `S3_ENDPOINT_URL`

**Auth:** `AUTH_MODE`, `AUTH_JWT_SECRET`, `AUTH_JWT_ALGORITHM`, `AUTH_JWT_ISSUER`, `AUTH_JWT_AUDIENCE`, `AUTH_JWT_TTL_HOURS`, `API_AUTH_MODE`, `NEXT_PUBLIC_API_AUTH_MODE`, `INTEGRATIONS_SECRET`, `SEED_DEV_PASSWORD`

**Dev identity helpers:** `NEXT_PUBLIC_DEV_USER_ID`, `NEXT_PUBLIC_API_USER_ID`, `DEV_USER_ID`, `API_USER_ID`, `NEXT_PUBLIC_API_BEARER_TOKEN`, `API_BEARER_TOKEN`

**Web/API URLs:** `NEXT_PUBLIC_API_BASE_URL`, `API_INTERNAL_BASE_URL`, `API_PROXY_TARGET`

**Rate limit / telemetry:** `RATE_LIMIT_ENABLED`, `RATE_LIMIT_WINDOW_SECONDS`, `RATE_LIMIT_MAX_REQUESTS`, `TELEMETRY_ENABLED`, `TELEMETRY_SERVICE_NAME`

**Canvas:** `CANVAS_OAUTH_CLIENT_ID`, `CANVAS_OAUTH_CLIENT_SECRET`, `CANVAS_OAUTH_REDIRECT_URI`, `CANVAS_OAUTH_SUCCESS_URL`, `CANVAS_OAUTH_FAILURE_URL`, `CANVAS_DEFAULT_BASE_URL`, `CANVAS_OAUTH_SCOPES`

**Google:** `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_OAUTH_REDIRECT_URI`, `GOOGLE_OAUTH_SUCCESS_URL`, `GOOGLE_OAUTH_FAILURE_URL`, `GOOGLE_OAUTH_SCOPES`

**AI / embeddings:** `CURSOR_API_KEY`, `CURSOR_MODEL`, `CURSOR_OPTIMIZE_FOR`, `CURSOR_AGENT_CWD`, `EMBEDDINGS_PROVIDER`, `OPENAI_API_KEY`, `OPENAI_EMBEDDINGS_MODEL`, `SENTENCE_TRANSFORMERS_MODEL`

**Worker:** `WORKER_MAX_PARSE_ATTEMPTS`, `WORKER_LEASE_SECONDS`, `WORKER_LOG_LEVEL`, `WORKER_ID`, `WORKER_FAILURE_INJECTION_RESOURCE_IDS`, `JOB_WEBHOOK_URL`

**iOS CI:** `CAP_SERVER_URL` plus the Apple secret names in §9

**Tests:** `TEST_DATABASE_URL`, `E2E_API_BASE_URL`, `E2E_WEB_BASE_URL`

Lightsail script also writes `PUBLIC_APP_ORIGIN` (not read by `Settings`).

---

## 12. Tests and CI

GitHub Actions `.github/workflows/ci.yml` on push and PR:

| Job | What it does |
|---|---|
| `migrations` | Alembic upgrade twice, downgrade to 0008, upgrade, `scripts/check_migrations.py` |
| `web_lint` | pnpm lint, typecheck, Next build |
| `api_tests` | contract check + full pytest + reliability subset |
| `api_tests_postgres` | auth/ownership/migrations against Postgres |
| `worker_smoke` | import `worker.main` |
| `e2e` | Compose stack with **`AUTH_MODE=dev`**, migrate, seed, Playwright |

API tests: `apps/api/tests/` (23 files). Default DB is SQLite unless `TEST_DATABASE_URL` is set. Redis is fakeredis in the client fixture.

Playwright (`apps/web/e2e/`):

- `full-flow.spec.ts` — API-level upload/index/search/AI/notes/planner
- `upload-search.spec.ts`
- `a11y.spec.ts` — axe + route smoke, including legacy routes
- `ipad-web-smoke.spec.ts`
- `flow-stepper.spec.ts`, `paper-alignment.spec.ts`, `theme.spec.ts` — CSS/DOM harnesses
- `math-latex.spec.ts`, `pen-input.spec.ts`, `study-metrics.spec.ts` — pure logic

Gaps in test coverage: no automated tests for native Swift plugins, Canvas live sync, Google OAuth, Cursor calls, or TestFlight. E2E runs in **dev auth**, not bearer, so login/JWT UI is weakly covered. CI e2e overrides `AUTH_MODE=dev` even though `env.example` defaults to bearer.

`apps/web/src/lib/api-contract.json` looks leftover/stale compared with `apps/web/lib/types.ts`. The CI contract script only checks Resource and Task field names.

---

## 13. Half-built, stubbed, flagged, or docs-only

| Item | Reality |
|---|---|
| `packages/*` | Empty reserved folder |
| Gradescope | R&D doc only (`docs/product/gradescope-integration-rd.md`) |
| Google Calendar | Not in code |
| pgvector | Feasibility doc only; embeddings are JSON |
| S3 storage | Partial: put/delete if boto3 present; content streaming 501; boto3 not in requirements |
| sentence-transformers | Code path exists; packages commented out of requirements |
| PDF annotation (persistent highlights on page coords) | Roadmap only; StudyFlows highlighting is selection-based, not a stored annotation layer |
| `/notes` handwriting recognition | Save/load strokes only |
| PWA install hint | Component stubbed to `null` |
| `AuthGate` | Pass-through stub |
| Microphone / spoken answers | Permission string only |
| Native iOS client (non-WebView) | Not built; Capacitor loads remote web |
| Job operator UI | API only |
| `scripts/setup-desktop-stability.sh` | Empty file |
| `infra/aws/user-data.sh` | Referenced by Lightsail script, **missing from repo** |
| README route list | Incomplete vs current routers (no auth, Canvas, Google, study-flows, handwriting, complete) |
| Several `docs/product/*` and ship-gate docs | Historical; some still say StudyFlows/iOS are future work |

Feature flags in the usual sense are rare. Behavior is mostly env-gated: AI key, embeddings provider, storage backend, auth mode, runtime profile.

---

## 14. Known gaps, risks, and tech debt

**Product / UX**

- Primary nav hides Search, Notes, Study Lab, global Tasks/Resources; those pages still exist and can confuse.
- Course subnav no longer lists section tabs.
- Canvas default and email→URL mapping are TAMU-centric.
- Chapter detection is regex heuristics.
- StudyFlows rich state is a JSON blob on the run; backend step keys and UI actions are two different models.
- Summary “scoring” is token overlap, easy to game, not semantic.
- `/notes` and StudyFlows notebook are two different note UIs.

**Correctness / LMS**

- Canvas session cookies expire; sync then fails until the user signs in again.
- QR/mobile_verify path is brittle and policy-risky.
- Student Canvas file APIs 403; import quality depends on modules/HTML scraping.
- Thin page stubs still need repair/reindex.

**Security / ops**

- See §6.
- Single-node Lightsail, local disk uploads, published DB ports in Compose.
- Lightsail deploy script is incomplete in-repo (`infra/aws` missing) and generates new DB/JWT secrets on each run unless the instance already exists — re-running can desync secrets vs an existing volume if not careful. Read the script before using it.
- TestFlight host, Lightsail script, and Cloudflare docs disagree on the public URL.
- `env.example` still contains a local JWT placeholder; production profile rejects it, which is good, but Compose defaults `AUTH_JWT_SECRET` to `change-me` if unset.

**Engineering**

- README and several architecture/product docs lag the code.
- Worker evaluation doc predates DLQ/leases.
- Hybrid search comment still says “Phase 3.5 will add embeddings + pgvector”.
- Custom crypto, regex TOC parser, and 1600-line study-flows page are review hotspots.
- No shared packages; web types are hand-maintained.
- CI does not run iOS compile; TestFlight is a separate manual/tag workflow.

---

## 15. Suggested focus areas for an outside reviewer

1. **Auth and session handling** — JWT in localStorage, 30-day TTL, no revoke, passwordless account claim, bearer vs leftover dev mode.
2. **Canvas credential model** — session cookies, PAT, OAuth, and especially QR/`mobile_verify`; token encryption; TAMU Duo login plugin.
3. **StudyFlows data model** — client-owned excerpt JSON vs server tables; scoring quality; persistence and multi-device behavior.
4. **Ingestion correctness** — scanned PDFs without a text layer, Canvas HTML file extraction, 20 MB cap, local-disk durability.
5. **AI boundary** — Cursor agent used as a general LLM; prompt-injection via uploaded course files; Wikipedia fetch; handwriting images leaving the device when cloud fallback runs.
6. **iPad shell** — remote URL WebView, plugin registration after `cap sync`, TestFlight host vs OpenDNS, unused microphone permission.
7. **Deploy completeness** — missing `infra/aws` files, secret regeneration, CloudFront vs sslip.io vs mystudyflow.app, backups/restore evidence in older runbooks.
8. **Search/scale** — JSON embeddings, in-process ranking, no pgvector.
9. **Docs drift** — README, gap logs, and ship-gate audits vs current product.
10. **Test gap** — e2e on `AUTH_MODE=dev`; no native plugin tests; live LMS/OAuth untested in CI.

---

## 16. Quick file index

| Area | Start here |
|---|---|
| Web routes | `apps/web/app/` |
| Shell / nav | `apps/web/components/app-shell.tsx`, `AppNav.tsx` |
| StudyFlows UI | `apps/web/app/courses/[id]/study-flows/page.tsx` |
| Handwriting | `apps/web/lib/handwriting-recognize.ts`, `HandwritingPlugin.swift` |
| Canvas UI / API | `canvas-connect-panel.tsx`, `integrations_canvas.py`, `canvas_sync.py` |
| Google Drive | `integrations_google.py`, `google_drive.py` |
| API factory | `apps/api/app/main.py` |
| Auth | `deps.py`, `auth.py`, `auth_passwords.py` |
| Indexing | `apps/api/app/indexing/pipeline.py`, `apps/worker/worker/main.py` |
| Models | `apps/api/app/models/` |
| iOS CI | `.github/workflows/ios-testflight.yml` |
| App CI | `.github/workflows/ci.yml` |
| Compose | `docker-compose.yml` |
| Lightsail script | `scripts/aws-lightsail-up.ps1` |
