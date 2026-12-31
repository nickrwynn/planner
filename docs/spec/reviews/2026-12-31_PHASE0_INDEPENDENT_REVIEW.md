StudyFlows — Independent Phase 0 Architecture & Security Review
Repository: nickrwynn/planner (https://github.com/nickrwynn/planner?utm_source=chatgpt.com)
Pull request: PR #2 — Phase 0 master specification, repository audit, and planning pack (https://github.com/nickrwynn/planner/pull/2?utm_source=chatgpt.com)
Review date: December 31, 2026
Scope: Read-only architecture, product, security, and implementation-planning review.
Review verdict
Approve with amendments

Product direction
PASS

Documentation-only scope
PASS

Proposed technical architecture
PASS

Implementation tracker completeness
AMEND

Security remediation sequence
AMEND

Begin CI stabilization
GO

Phase 0 completion
NO-GO

Public beta / commercial deployment
NO-GO

My recommendation is to approve the planning direction and authorize preparation of WP-P0-CI-01, but require amendments to the Phase 0 documents before treating them as the finalized architectural and security acceptance baseline.

The overall direction is sound. I would not change our product vision, replace the existing technology stack, or abandon the proposed implementation strategy.

I would, however, tighten the security requirements and make the acceptance criteria substantially more rigorous.
1. Independently verified repository identity
Field	Verified value
Pinned baseline	9d023630edc930d7c36efb27ffe8c121306d8e6e
PR head	ffd9b911b8d1dab12c6ca5ed04064b9df715cf60
Target branch	main
Source branch	cursor/phase0-spec-audit-686b
PR status	Open, mergeable
Commits	2
Files added	12
Lines added	4,582
Lines removed	0
Application code changes	None
Database migration changes	None
Infrastructure changes	None
I retrieved the PR metadata, changed-file list, all 12 planning documents at the pinned PR head, and relevant implementation files at the pinned baseline.

The PR is genuinely documentation-only. Its mergeability does not, however, establish the correctness of the planning pack or the production readiness of StudyFlows.
2. Master specification compliance
I checked the proposed architecture against all 12 non-negotiable requirements in MASTER_SPEC.md, §93.
#	Non-negotiable	Planning assessment
1	Learning beyond school and academic courses	Aligned
2	Unified six-stage learning lifecycle	Aligned
3	Drag-and-drop learning methods	Aligned
4	Initial learning efficiency	Aligned
5	Natural-language schedules with selectable alternatives	Aligned
6	Insertion and partial/full schedule regeneration	Minor correction
7	Shared learning and scheduling state	Dependency correction
8	AI cannot silently take unauthorized control	Enforcement missing
9	Learning outcomes distinct from activity completion	Aligned
10	Preserve existing working functionality	Migration safeguards needed
11	Security, correctness, privacy and integrity	Strengthen gates
12	Controlled, verifiable work packages	Strengthen traceability
These are assessments of the planning documents, not claims that the features have already been implemented.

Importantly, the coding agent has correctly understood our latest learning architecture.

The six stages remain:
1

Orientation
Establish context and prerequisites.

2

Acquisition
Develop initial understanding.

3

Comprehension
Understand mechanisms and relationships.

4

Application
Develop independent competence.

5

Consolidation
Strengthen knowledge and skills.

6

Retention and Transfer
Maintain and generalize competence.

The acquisition, competence, and retention capabilities remain internal services supporting this framework. They are not proposed as separate competing learning workflows.

Similarly, the AI calendar design correctly separates language-model interpretation from mathematical schedule generation and independent validation.

I would preserve both decisions.
3. Review of the Phase 0 deliverables
Document	Verdict	Required improvement
MASTER_SPEC	Approve with addendum	Incorporate our newer subscription strategy
A — Current-state audit	Amend	Correct several factual details and add security findings
B — PRD traceability	Amend	Explicit requirement-to-package and requirement-to-test mapping
C — Technical architecture	Amend	Strengthen trust boundaries, ownership, and authorization
D — Learning Path migration	Amend	Define dual-write consistency, deletion semantics, and rollback
E — Six-stage StudyFlow	Approve with amendments	Handle duplicate method instances, legacy migration, concurrent edits
F — AI calendar	Approve with amendments	Tighten insertion semantics, feasibility, and independent validation
G — Learning intelligence	Approve with amendments	Introduce foundational learning events earlier
H — Implementation tracker	Amend	Add missing packages, dependencies, and mandatory exit gates
I — Security readiness	Amend	Address additional security findings before beta
J — Testing and release	Amend	Require actual passing tests, production-equivalent configuration, and verified recovery
OWNER_DECISIONS	Amend	Resolve the decisions listed later in this review
3.1 Important commercial update
The current master specification and owner-decision table still refer to:
- Plus: $7.99/month.
- Pro: $14.99/month.
That reflects the older pricing suggestion rather than our latest discussion.

The new proposed commercial baseline should be:
Plan	Monthly price	Proposed annual price
Free	$0	$0
Calendar	$4.99	$39.99
Complete	$8.99	$79.99
New users would receive a proposed 14-day trial of Complete, exposing them to both flagship capabilities.

The monthly prices are your latest proposed pricing direction. The annual prices, permanent free tier, and trial length were my recommendations and should remain subject to your confirmation.

I recommend creating a versioned commercial addendum rather than silently changing the frozen original specification.
4. Current-state audit: confirmed findings and corrections
4.1 Authentication problem
Confirmed from source code.

The reported TestFlight behavior is consistent with the implementation.

Relevant files:
- app-shell.tsx, lines 16–35 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/web/components/app-shell.tsx?utm_source=chatgpt.com#L16-L35)
- auth.ts, lines 10–45 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/web/lib/auth.ts?utm_source=chatgpt.com#L10-L45)
- deps.py, lines 36–68 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/api/deps.py?utm_source=chatgpt.com#L36-L68)
- api.ts, lines 49–76 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/web/lib/api.ts?utm_source=chatgpt.com#L49-L76)
The frontend considers the presence of a stored token sufficient to display the signed-in application. It does not establish whether the token remains valid.

The backend correctly rejects invalid credentials, but the frontend has no centralized session-recovery mechanism.

This is a confirmed application defect. The underlying reason your particular token became invalid remains unconfirmed.
4.2 CI failures
Independently confirmed from GitHub Actions logs, not merely accepted from Cursor's audit.

Baseline CI run 52936071903 (https://github.com/nickrwynn/planner/actions/runs/52936071903?utm_source=chatgpt.com)
Database migrations

PASS

Web lint, typecheck and build

PASS

PostgreSQL API tests

PASS

Worker smoke test

PASS

API tests
ModuleNotFoundError: No module named 'app'

FAIL

End-to-end tests
Playwright browser installation failed

FAIL

The two failure logs establish:
1. The ordinary API test job fails during test collection because Python cannot import app.
2. Playwright 1.59.1 fails to install Chromium for the runner's Ubuntu 26.04 environment.
Official Playwright CI guidance supports running tests with compatible browser dependencies or using a version-matched Playwright container. 

Playwright

The proposed CI restoration package is therefore justified.
4.3 Production account claiming
Confirmed. High priority.

auth.py, lines 55–69 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/api/routes/auth.py?utm_source=chatgpt.com#L55-L69) allows an existing user with a null password hash to be assigned a password through the registration endpoint.

The implementation comments describe this as a development convenience, but the branch is not restricted to development mode.

This must be removed from production authentication.

An existing passwordless user's data must not be deleted merely to fix the problem. A securely authorized account recovery or migration mechanism is necessary.
4.4 PostgreSQL and Redis exposure
Confirmed configuration risk; actual internet exposure is unverified.
- docker-compose.yml, lines 1–18 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/docker-compose.yml?utm_source=chatgpt.com#L1-L18) publishes both database and Redis ports.
- pg_hba.conf (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/infra/postgres/pg_hba.conf?utm_source=chatgpt.com) permits passwordless trusted connections, including over network interfaces.
The Lightsail firewall may currently prevent external access. That is not an adequate substitute for private service networking and database authentication.

Production requirements should include:
- No externally published PostgreSQL or Redis ports.
- Authenticated database connections.
- Least-privilege application database roles.
- Restricted administrative access.
- Verification of the resolved production Compose configuration.
- Confirmation of the actual deployed network configuration.
If the current deployment contains real user data, I would verify and contain this exposure immediately rather than wait until the complete deployment work package is implemented.
4.5 S3 implementation
The audit's conclusion is correct, but its description needs refinement.

storage/s3.py (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/services/storage/s3.py?utm_source=chatgpt.com) contains actual put_object and delete_object calls. These are not entirely unimplemented stubs.

The backend remains incomplete because of missing dependencies and the resource-content retrieval path.

I approve retaining local storage during private beta, provided backup and recovery are treated as mandatory.
4.6 Deployment report correction
The security document warns that infra/aws/last-deploy.json contains secrets.

Inspection of aws-lightsail-up.ps1, lines 282–292 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/scripts/aws-lightsail-up.ps1?utm_source=chatgpt.com#L282-L292) shows that this particular generated file contains deployment metadata, including infrastructure identifiers and public origins, rather than JWT signing secrets or passwords.

The file should still be excluded from version control where it is environment-specific.

The more direct deployment security concerns are the handling of temporary deployment scripts, .env permissions, disabled SSH host-key verification, and recurring secret regeneration.
5. Additional security findings the audit missed
These are the most important additions I would make to the security plan.
5.1 SEC-NEW-01 — JWT purpose separation
P0 — Authentication boundary
The application uses JWTs for both access tokens and OAuth state.

Relevant files:
- deps.py, lines 44–64 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/api/deps.py?utm_source=chatgpt.com#L44-L64)
- canvas_oauth.py, lines 24–55 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/services/canvas_oauth.py?utm_source=chatgpt.com#L24-L55)
- google_oauth.py, lines 29–57 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/services/google_oauth.py?utm_source=chatgpt.com#L29-L57)
Both OAuth implementations can fall back to the authentication signing secret. Meanwhile, the API bearer validator does not explicitly require an access-token purpose.

This creates a potential cross-token authorization vulnerability when the signing keys are shared and the optional issuer and audience constraints do not distinguish the tokens.

I have not executed a reproduction against the application.

Required remediation:
- Separate access-token signing, OAuth-state authentication, and integration encryption keys.
- Require explicit token purposes and appropriate issuer/audience validation.
- Use single-use, expiring OAuth state with replay protection.
- Test rejection of OAuth-state tokens at protected API endpoints.
- Establish a controlled migration for existing access tokens.
RFC 8725 recommends mutually exclusive validation rules for different types of JWTs to prevent tokens from being accepted in the wrong context. 

JSON Web Token Best Current Practices

5.2 SEC-NEW-02 — Outbound integration request validation
P0 — Integration security
canvas_client.py (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/services/canvas_client.py?utm_source=chatgpt.com) accepts HTTP and HTTPS base URLs, follows redirects, performs pagination, and downloads resources from supplied URLs.

The URL normalization function does not itself establish that the destination is an authorized Canvas institution.

This raises potential server-side request forgery (SSRF) and credential disclosure risks.

The same trust boundary must be examined across OAuth exchanges, resource downloads, and pagination.

Required remediation:
- Allowlist approved educational institutions.
- Require HTTPS for production integrations.
- Validate outbound destinations and redirects.
- Prevent requests to unauthorized private infrastructure.
- Restrict credential forwarding to explicitly authorized origins.
- Apply network-level egress protections.
- Limit pagination, response sizes, and request durations.
OWASP recommends destination allowlisting and controlling redirects when an application communicates with known external services. 

OWASP Cheat Sheet Series

I would require this work before expanding Canvas availability.
5.3 SEC-NEW-03 — Rate limiting is weaker than the audit indicates
P0 — Abuse prevention
rate_limit.py, lines 20–45 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/api/middleware/rate_limit.py?utm_source=chatgpt.com#L20-L45) constructs rate-limit identities using request headers before authentication is established.

Those identities are not necessarily trustworthy.

Additionally, the rate limiter fails open when Redis encounters an error.

This matters particularly for:
- Registration.
- Login.
- Password recovery.
- AI-generated content.
- Resource ingestion.
- Integration connections.
- Schedule generation.
The problem is not merely preventing malicious access. It is also protecting the business from uncontrolled AI and infrastructure costs.

Required remediation: Use validated identities, trustworthy network-level signals, endpoint-specific limits, account-level quotas, concurrency restrictions, and explicit failure policies.

Authentication and expensive AI operations should not become unrestricted when the rate-limiting service becomes unavailable.
5.4 SEC-NEW-04 — The AI agent is not demonstrably sandboxed
P0 — AI execution boundary
llm.py (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/ai/llm.py?utm_source=chatgpt.com) explicitly instructs the Cursor agent not to edit files, execute shell commands, or call tools.

It also configures a separate working directory.

However:

A prompt instruction and a separate working directory are not sufficient evidence of an enforced security sandbox.

The current AI architecture requires verification of:
- Actual filesystem permissions.
- Tool availability.
- Process execution capabilities.
- Environment-variable exposure.
- Network access.
- Cross-user isolation.
- Temporary file separation.
- Maximum operation duration.
- Maximum cost per request.
Until those restrictions are verified, Cursor should remain a controlled development or private-testing provider rather than an unrestricted production agent for arbitrary uploaded content.

We do not necessarily need to replace Cursor immediately. We do need to establish its true security boundary.
5.5 SEC-NEW-05 — Client-side bearer fallbacks
High priority
api.ts, lines 28–45 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/web/lib/api.ts?utm_source=chatgpt.com#L28-L45) supports shared environment-supplied bearer tokens, including browser-visible NEXT_PUBLIC_* variables.

These are development conveniences that should be explicitly prohibited in production.

There is also a server-side shared-token fallback that needs review before introducing multi-user server-rendered functionality.

Production invariant: Every user-facing request for private data must be authenticated as the actual requesting user, not through a shared application token.
5.6 SEC-NEW-06 — Production builds are not sufficiently reproducible
High priority
apps/web/Dockerfile (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/web/Dockerfile?utm_source=chatgpt.com) installs dependencies with --frozen-lockfile=false and does not copy the workspace lockfile before dependency installation.

Consequently, a deployed dependency set may differ from the dependency set tested in CI.

This is particularly relevant given the existing Playwright failure.

I would incorporate:
- Frozen dependency installation.
- Pinned build dependencies.
- Controlled dependency updates.
- Vulnerability scanning.
- Secret scanning.
- Build artifact identification.
- Reproducible deployment manifests.
GitHub also recommends immutable action references or equivalent dependency locking for workflow supply-chain security. 

GitHub Docs

5.7 SEC-NEW-07 — Deployment success is not necessarily verified
High priority
The deployment script permits a failed health check to be ignored and subsequently emits DEPLOY_OK.

See aws-lightsail-up.ps1, lines 186–192 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/scripts/aws-lightsail-up.ps1?utm_source=chatgpt.com#L186-L192).

That contradicts the project's reliability and verification philosophy.

A deployment should only be marked successful after:
- Migrations succeed.
- Services start.
- Health and readiness checks pass.
- Authentication is verified.
- Resource access is verified.
- The deployed version matches the approved candidate.
Additionally, secret-bearing temporary scripts should be securely handled and deleted after use. SSH host identity should be verified.
6. Product architecture amendments
6.1 Universal Learning Path migration
Document D proposes preserving the existing courses table while introducing learning_paths.

I approve this approach, but the migration needs a more complete consistency contract.
Current proposed structure
Learning Path
Universal learning entity
Academic
Retained course association

Nonacademic
No course required

Resources

StudyFlows

Concepts & skills

Tasks

Notes

Assessments

Required migration amendments
Risk	Requirement
Duplicated course and path metadata	Define which entity owns each field
Course modified through legacy API	Update the associated Learning Path consistently
Canvas synchronization	Create or update course/path associations transactionally
Course deletion	Explicitly define what happens to learning history
Cross-user associations	Prevent at service and database levels where practical
Repeated migration	No duplicate paths or associations
Failed migration	Safe recovery without partial data corruption
Downgrade after new paths exist	Preserve nonacademic data
Canvas institution changes	Namespace external identifiers by institution or connection
The final point is especially important.

canvas_sync.py, lines 315–376 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/services/canvas_sync.py?utm_source=chatgpt.com#L315-L376) identifies imported courses by user, provider, and Canvas course ID. That does not necessarily distinguish courses from different Canvas institutions.

The existing code also includes automatic adoption and reconciliation of manually created courses.

Test these cases before adding another associated entity.

I would make migration integrity an explicit acceptance criterion, rather than simply requiring an idempotent backfill.
6.2 Six-stage StudyFlow architecture
Document E is conceptually sound.

However, there is a conflict between the existing database schema and the new requirement that users can duplicate learning methods.

study_flow.py, lines 44–54 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/apps/api/app/models/study_flow.py?utm_source=chatgpt.com#L44-L54) currently gives each run a unique step_key.

That model needs to distinguish:
Identity	Example
Method type	Quiz
Method version	Quiz v1
Template method instance	First prerequisite quiz
Runtime activity instance	Acquisition quiz attempt 3
Assessment attempt	Particular submission
A user must be able to add multiple quizzes, summaries, or worked examples without identity collisions.
Legacy template migration
The existing default sequence is:
Comment
  → Sample problem
  → Summarize
  → Flashcards
  → Hide, recall and summarize
  → Quiz

The proposed six-stage placement is appropriate for a compatibility template, but moving activities into different stages can change their execution order.

Therefore:
- Existing completed runs: Remain historical records.
- Existing in-progress runs: Continue under their original sequence or an explicitly approved migration.
- Legacy templates: Import without silently losing custom configurations.
- New templates: Use the six-stage framework.
- Missing historical stages: Remain unassessed rather than being marked complete.
- Multiple device templates: Resolve competing versions explicitly instead of allowing the last device to overwrite everything.
A migration should preserve what users actually accomplished, not retroactively reinterpret old activities as evidence of mastery.
6.3 AI calendar design
Document F is largely approved.

I do see one direct inconsistency with our decisions.

The current description of Find a spot says:
Insert; move nothing locked.

That is insufficient.

We agreed that Find a spot should insert an activity without moving anything.

The distinction must be explicit:
Scope	Permitted changes
Find a spot	Insert the new activity; move no existing activity
Adjust locally	Move flexible activities within a defined local window
Replan today	Reorganize remaining flexible activities today
Replan this week	Reorganize remaining flexible activities this week
Replan everything	Reorganize the remaining planning horizon
Even full regeneration must preserve locked commitments, completed history, and underlying task deadlines.
Solver outcome requirements
I would also require distinct states for:
Status	Meaning
OPTIMAL	Best solution established under the defined objective
FEASIBLE	Valid solution found; optimality not established
INFEASIBLE	Solver established that no solution satisfies the modeled constraints
UNKNOWN / TIMEOUT	Solver has not established feasibility or infeasibility
INVALID_INPUT	Scheduling inputs are invalid or incomplete
STALE_PROPOSAL	Calendar changed since proposal generation
A timeout must never be incorrectly presented as proof that no schedule exists.
Independent schedule validator
The validator must verify more than the absence of overlapping activities.

It needs to independently check:
- Task coverage.
- Required work duration.
- Remaining effort.
- Deadline integrity.
- Activity locks.
- Completed history.
- Travel and setup time.
- Dependencies.
- Session-splitting restrictions.
- Recurrence.
- Availability.
- Time zones and daylight-saving transitions.
- Authorized scope of rescheduling.
- Absence of silently dropped commitments.
For larger calendars, test the solver and validator with generated combinations of scheduling inputs, not just hand-written examples.
6.4 Learning intelligence should begin collecting evidence earlier
Document G and the implementation tracker place the learning event ledger primarily in Phase 5.

I disagree with that timing.

The full knowledge graph, learner-state model, and retention algorithms can wait. But the basic learning event format should be established when the six-stage execution engine is implemented.

Otherwise, we risk introducing learning activities and assessments during M2–M4 without consistently capturing the evidence required by M5.

I would divide learning intelligence into:
Capability	When to implement
Learning event schema	M2
Method and template version tracking	M2
Assessment attempts and assistance	M2
Active learning duration	M2
Confusion and intervention outcomes	M4
Time to Initial Competence	M4
Knowledge graph	M5
Probabilistic mastery model	M5 or later
Advanced retention modeling	M5
Method recommendation analytics	M5 or later
We should collect defensible learning evidence from the beginning, without prematurely building complicated adaptive algorithms.
7. Traceability and work-package governance
I approve the decision to use the three-stage development workflow we have employed for your other software projects.

However, the tracker is not yet as rigorous as your HFT project trackers.

I counted 89 distinct requirement IDs in B_PRD_TRACEABILITY.md.

When checking those IDs against literal references, declared wildcard groups, and explicit ranges in H_IMPLEMENTATION_TRACKER.md, 21 did not have an explicit matching package reference.

Some are legitimate cross-cutting requirements. Nevertheless, they need an assigned implementation or governance responsibility.

Examples include:
Requirement	Concern
SF-PRD-003	AI approval and reversibility
SF-BLD-007	AI-generated learning templates
SF-CTL-001	Manual, assisted, and adaptive modes
SF-TIC-001	Time to Initial Competence
SF-ME-001	Learning-method effectiveness
SF-AI-003	Grounding and untrusted resources
SF-AI-004	Deterministic validation
SF-UX-006	Accessibility
SF-GRD-001	Grade forecasting
SF-SEC-004	AI security
SF-OPS-002	Observability
There are also requirements grouped under broad entries that would benefit from more specific acceptance criteria.
Required traceability structure
Field	Purpose
Requirement ID	Stable specification reference
Requirement wording	Authoritative behavior
Priority	P0, P1, P2
Milestone	Delivery grouping
Work package	Responsible implementation unit
Acceptance control	What must be demonstrated
Test identifier	How the requirement is verified
Implementation commit	Code provenance
Verification evidence	Actual results
Status	Open, cleared, blocked, deferred
Owner decision	Authorized exceptions or changes
Do not mark a requirement implemented simply because it appears in the architecture documentation.
8. Owner decisions — specification assumptions
These are my formal recommendations for every item in OWNER_DECISIONS.md, §1.
Item	Decision	Reasoning
Scheduling solver	Approve	OR-Tools CP-SAT is a suitable initial candidate for discrete schedules and constraints. Require performance evaluation and an independent validator.
Mastery model	Approve	Begin with transparent evidence-based rules. Evaluate BKT after meaningful assessment data exists.
Spaced repetition	Approve	Evaluate FSRS against simpler baselines. Do not force a flashcard memory model onto physical or procedural skills.
Mathematical validation	Approve	Evaluate SymPy and deterministic tools. Require domain-aware validation and resource limits.
Database	Approve	PostgreSQL is sufficient initially, including relational graph structures. Evaluate pgvector when justified.
Architecture	Approve	Preserve the modular monolith, worker, and existing frontend/native shell.
Navigation	Approve as hypothesis	Today, Calendar, Learning Paths, Study, Library, and Insights are reasonable. Validate through usability testing.
Pricing	Amend	Replace Plus/Pro assumptions with Calendar $4.99 and Complete $8.99 monthly as the latest pricing hypotheses.
Development governance	Approve	Adopt controlled three-stage work packages, with immutable verification evidence and independent acceptance.
Initial market	Approve with qualification	College STEM students are the initial marketing market. Universal functionality must remain a day-one architectural requirement.
The distinction in the final row is important:

We are not building an academic application and later attempting to generalize it. We are building a universal application and initially marketing it to students.
9. Owner decisions OD-01 through OD-20
9.1 Decisions currently blocking implementation
ID	Recommendation	Reasoning
OD-01	AMEND	Approve Phase 0 as a planning foundation, conditional upon the corrections in this review. Do not declare M0 complete.
OD-02	AMEND	CI first for implementation verification, but immediate containment of any exposed production risks must not wait. Expand the subsequent sequence.
OD-03	APPROVE	Fix session recovery immediately, then complete refresh, secure storage, and revocation before broader beta.
OD-04	AMEND	Permit localStorage temporarily for controlled remediation only. Require a secure session architecture and removal of shared browser bearer fallbacks before broader beta.
OD-05	AMEND	Keep compatibility temporarily; shorten access-token lifetime after refresh/revocation exists. Verify deployed configuration actually propagates the setting.
OD-06	APPROVE	Disable unauthenticated passwordless account claiming in production. Preserve existing account data.
OD-07	AMEND	Prefer authorized OAuth or permitted PAT access. Do not expose Canvas cookie capture to broader beta absent authorization and security review.
OD-08	APPROVE	Disable unofficial QR/mobile verification functionality unless institutionally authorized. Enforce the restriction on the backend.
OD-09	AMEND	Approve local storage for private beta only after a database-and-file recovery drill. Do not enable incomplete S3 support.
OD-10	AMEND	Use one verified, stable HTTPS production origin. Prefer the custom domain if campus access, certificates, callbacks, and WebView behavior are validated.
Regarding OD-04, OWASP advises against storing authentication credentials in browser localStorage because scripts executing within the origin can access them. 

OWASP Cheat Sheet Series

I would evaluate same-origin, HttpOnly secure session cookies for the web application and appropriate secure native storage where genuinely required. Request-forgery protections must be included in that design.

Given the existing remote WebView architecture, there may be no reason to introduce separate native token handling if the secure web session works correctly on iOS.
9.2 Remaining decisions
ID	Recommendation	Reasoning
OD-11	APPROVE	Keep Capacitor. Require origin restrictions and native bridge security tests rather than immediately rewriting the iOS app.
OD-12	AMEND	Keep courses as a compatibility facade, but define field authority, institution identity, association consistency, deletion handling, and migration rollback.
OD-13	AMEND	Approve the mapping for new compatibility templates. Preserve existing run semantics and custom configurations. Do not silently reorder in-progress runs.
OD-14	APPROVE	Targeted remediation becomes the default for new flows. Existing user-configured behavior must be preserved where appropriate.
OD-15	AMEND	Retain Cursor as an adapter, conditional on demonstrated isolation and cost controls. Provider switching need not block CI remediation.
OD-16	APPROVE	Preserve the manual calendar and implement AI scheduling as a parallel flagship workstream after M0.
OD-17	APPROVE	Retain completion terminology. Grade forecasting requires actual grading data and clearly documented assumptions.
OD-18	AMEND	Privacy review, disclosure, retention, and third-party data-processing safeguards are needed before inviting external users—not merely before institutional sales.
OD-19	AMEND	Pin a known-compatible runner and Playwright version, enforce frozen dependency installs, and require both development and production-equivalent bearer test coverage.
OD-20	APPROVE	Merge PR #1 separately if useful, but mark it as a baseline-specific functionality document rather than perpetually current documentation.
I disagree most strongly with deferring session security, AI isolation, integration credential security, and backup recovery until they become immediate problems.

Those are foundational requirements.
10. Critique of the first five work packages
WP-P0-CI-01 — Restore CI
GO — With amended acceptance contract
The package is correctly positioned first.

It should remain narrowly scoped to CI infrastructure and the test harness.
Additional issue
The current CI workflow explicitly sets:
AUTH_MODE=dev

However, the env.example frontend authentication settings remain bearer-oriented unless separately overridden.

That can create inconsistent authentication behavior between the frontend and API even after Playwright installation is repaired.
Required acceptance criteria
1. Both ordinary pytest invocations execute successfully using a correct package import configuration.
2. Existing test coverage is preserved.
3. Playwright and the runner use a demonstrated compatible combination.
4. Dependency installation uses the repository lockfile.
5. Existing development-mode E2E tests execute and pass.
6. A separate bearer-authentication E2E path runs against an isolated, production-equivalent configuration.
7. Valid registration, login, protected-resource access, and unauthorized-request rejection are tested.
8. The test environment does not use live production credentials.
9. The workflow fails when required tests fail.
10. Every required CI job passes on the candidate SHA.
I would use python -m pytest from apps/api as the initial repair, subject to verifying the resulting test execution.

Do not remove failing tests, disable security checks, or mark required jobs as non-blocking to obtain a green workflow.

The full session-recovery behavior should be tested in AUTH-01 after it is implemented.
WP-P0-AUTH-01 — Session recovery
APPROVE
The package is appropriately sized if restricted to frontend session validation and recovery.

The target session state should be explicit:
Application starts

Validate stored session
GET /auth/me
Valid
Load authenticated workspace

Invalid
Clear session and request sign-in

Temporary network or server failure: Show a recoverable connection error rather than automatically destroying the user's session.

Important negative tests:
- Expired token.
- Invalid signature.
- Missing token.
- Deleted user.
- Offline startup.
- Server unavailable.
- Concurrent 401 responses.
- Old requests returning after a new login.
- Incorrect login credentials.
- Canvas authorization failure that does not invalidate the StudyFlows session.
Do not blindly log the user out for every possible 401 response without distinguishing the request context.
WP-P0-AUTH-02 — Stable secrets and account-claim lockdown
SPLIT REQUIRED
This package combines three substantial responsibilities:
1. Deployment secret lifecycle.
2. Account-claim protection.
3. Access-token lifetime and session redesign.
I would split it.
Proposed package	Scope
WP-P0-AUTH-02A	Account-claim lockdown, access-token purpose separation, negative authorization tests
WP-P0-OPS-02	Stable secret provisioning, key separation, credential migration
WP-P0-AUTH-03	Secure session storage, refresh rotation, revocation, token expiration policy
Account takeover prevention and authentication token boundaries should not be contingent on completing the entire deployment system.

Note that adding a dedicated INTEGRATIONS_SECRET to a deployment that previously used the JWT secret requires a credential migration. Simply setting the new key could render previously encrypted Canvas and Google credentials unreadable.
WP-P0-OPS-01 — Deployment
APPROVE WITH EXPANDED CONTROLS
This package needs more stringent acceptance criteria than confirming the missing bootstrap script exists and production ports are hidden.

Require:
- Reproducible clean initialization.
- Reproducible redeployment.
- Private database and Redis networking.
- Authenticated database access.
- Stable public origin.
- Verified TLS behavior.
- SSH host verification.
- Correct secret provisioning.
- No production development-authentication fallback.
- Successful migration and readiness checks.
- Verified rollback.
- Explicit failure on deployment errors.
The package may need to be split into infrastructure isolation and deployment reproducibility if the Stage 1 plan becomes too large.
WP-P1-LP-01 — Learning Paths
APPROVE AFTER M0
The proposed first non-security feature package is correct.

I would narrow its initial implementation to:
- Additive Learning Path schema.
- Existing course backfill.
- Ownership-protected APIs.
- Course/path compatibility.
- Manual nonacademic path creation.
- Resource and notebook associations.
- Migration verification.
Natural-language curriculum generation should be a separate follow-on package rather than increasing migration risk.

The Learning Path foundation must be usable without an LLM or educational institution.
11. Missing work packages and revised implementation sequence
The original five-package sequence advances to feature development too quickly.

In particular, Document H treats M0 as having open risks that may be explicitly accepted without sufficiently defining which risks are acceptable and which must be resolved.

I recommend establishing three distinct gates.
Gate 0A
Development verification ready
Required CI jobs execute and pass. Test harness and commit evidence are reliable.
Gate 0B
Secure feature-development foundation
Critical authentication, authorization, deployment, storage and external integration boundaries are resolved or the affected capabilities are disabled.
Gate 0C
External beta ready
Secure sessions, tested recovery, appropriate privacy safeguards, AI isolation, abuse controls and operational monitoring are verified.

After Gate 0B, isolated feature development with synthetic test data can proceed while remaining external-beta requirements are completed.

Gate 0C must be passed before expanding access to real users.
11.1 Revised work-package sequence
Order	Work package	Scope
0	Immediate containment review	Establish current exposure; restrict affected production capabilities if necessary
1	WP-P0-CI-01	Restore CI and bearer test coverage
2	WP-P0-AUTH-01	Session recovery
3	WP-P0-AUTH-02A	Account-claim lockdown and token-purpose validation
4	WP-P0-OPS-01	Private infrastructure, stable production origin, reproducible deployment
5	WP-P0-OPS-02	Secret lifecycle, key separation and migration
6	WP-P0-STO-01	Local storage durability and verified recovery
7	WP-P0-SEC-01	Canvas policy, credential security, outbound request restrictions
8	WP-P0-SEC-02	Rate limiting, abuse protection, browser/native security boundaries
9	WP-P0-AI-01	AI isolation, permissions, provider budgets
10	WP-P0-AUTH-03	Secure sessions, refresh, revocation and expiration
11	WP-P0-REL-01	Final foundation verification and beta-readiness review
12	WP-P1-LP-01	Universal Learning Path foundation
13A	WP-P1-SF-01	Six-stage method registry and template model
13B	WP-P1-CAL-01	AI calendar scheduling domain, solver and validator
The package names I added are proposed identifiers. Cursor should reconcile them with the tracker rather than create overlapping work packages.

This table represents a logical dependency order, not a requirement that every package be developed strictly sequentially.

In particular, authentication, infrastructure, and storage planning can overlap after CI is restored.
11.2 Feature-development dependency graph
M0 — Secure foundation
CI, authentication, deployment, storage, security
Learning workstream
M1 — Learning Paths
M2 — Six-stage builder
M4 — Initial learning
M5 — Intelligence

Calendar workstream
Scheduling domain
Solver and validator
Schedule alternatives
M3 — Dynamic rescheduling

M6 — Integrated learning and scheduling

M7/M8 — Product and commercial readiness

UX, accessibility, testing, security, and commercial instrumentation should be developed incrementally rather than deferred entirely to the final milestones.
The tracker must also correct its M6 dependency discrepancy: the summary graph references M2 and M3, while the specific learning-aware scheduling package references M3 and M5.

Basic learning-to-calendar integration can begin after M2 and M3. Full mastery- and retention-aware scheduling additionally depends on M5.
12. Investigation of the bearer-token root cause
The deployment-secret hypothesis is technically credible.

However, we must distinguish three separate issues.
Issue	Status
Invalid tokens leave the frontend looking signed in	Confirmed from source
Lightsail deployment script regenerates signing secrets	Confirmed from source
A secret change caused your specific TestFlight failure	Not yet proven
aws-lightsail-up.ps1 (https://github.com/nickrwynn/planner/blob/9d023630edc930d7c36efb27ffe8c121306d8e6e/scripts/aws-lightsail-up.ps1?utm_source=chatgpt.com#L34-L42) generates a new JWT signing secret, and later overwrites the deployed .env.

The token lifetime defaults to 720 hours, or 30 days.
Leading causal hypothesis
1. Original login
Backend issues a token using signing key A.
2. Deployment
Deployment replaces signing key A with key B.
3. iPad resumes
Previously stored token remains in the WebView.
4. Authentication fails
Backend rejects the token, but the interface still considers the user signed in.
Plausible causal sequence, not a confirmed production trace.
Evidence required
Evidence	Interpretation
Last successful login timestamp	Establish token age
Token expiration metadata	Confirm or eliminate expiration
Actual deployment timestamps	Determine whether deployment occurred after login
Secure key-version history	Establish whether a signing-key change occurred
Effective backend issuer and audience settings	Identify validation configuration changes
Actual TestFlight origin	Confirm client/server identity
Fresh login followed by /auth/me	Establish current authentication functionality
Controlled staging redeployment	Verify whether a previously valid session remains valid
Application diagnostics should differentiate error categories internally without exposing credentials or sensitive implementation details to users.

Do not record raw JWTs, signing secrets, OAuth credentials, or complete authentication headers in GitHub, CI artifacts, or production logs.
Required deployment regression test
1. Deploy an isolated candidate environment.
2. Create a synthetic user.
3. Authenticate successfully.
4. Preserve the test session.
5. Redeploy using the supported deployment workflow.
6. Verify that ordinary redeployment does not unnecessarily invalidate the session.
7. Separately test intentional signing-key rotation and expected session recovery.
That test would directly address the proposed root cause.
13. Additional testing and release requirements
I recommend adopting the following cross-cutting controls immediately.
Control	Requirement
Git custody	Pin base, implementation and verification identities
Test evidence	Record command, environment, test counts, results and candidate SHA
Negative tests	Mandatory for authorization, constraints and migrations
Data preservation	Verify pre/post-migration counts and relevant data content
Production configuration	Test actual production-equivalent profiles, not just dev fixtures
Dependencies	Frozen versions and documented updates
Backup	Verify restoration, not merely backup creation
Rollback	Demonstrate recovery from failed deployment
Accessibility	Required for new user-facing interfaces
Observability	Structured events without sensitive payloads
Secrets	No credentials in source, logs or verification artifacts
Feature flags	Disable incomplete or unverified capabilities by default
For StudyFlows, I would use a lighter version of the governance process we use on your HFT frameworks. The same principles apply, but we should avoid process overhead that makes ordinary UI improvements unnecessarily slow.

Substantial authentication, migration, scheduling, learning-model, and infrastructure changes should undergo full three-stage verification.

Small copy corrections and low-risk visual fixes can use a proportionate review process.
14. Approval block to send to Cursor
The following is my recommended owner-approval response. Review the proposed decisions, particularly those concerning Canvas access and subscription pricing, before adopting it.
StudyFlows — Phase 0 Planning Approval (with amendments)
1. Governance
Repository: nickrwynn/planner
- Pinned baseline: 9d023630edc930d7c36efb27ffe8c121306d8e6e
- Reviewed PR: #2
- Reviewed documentation head: ffd9b911b8d1dab12c6ca5ed04064b9df715cf60
Disposition:
- Phase 0 product direction: APPROVED.
- Phase 0 technical architecture: APPROVED WITH AMENDMENTS.
- Phase 0 completion: NOT CLEARED.
- WP-P0-CI-01 Stage 1 planning: AUTHORIZED.
- External beta and commercial production: NO_GO.
Preserve MASTER_SPEC.md as the original specification baseline. Record subsequent approved amendments in a versioned addendum.

Do not modify production infrastructure, deploy new application versions, merge implementation PRs, or proceed beyond an approved work-package scope without authorization.
2. Approved product and architecture decisions
1. Use universal Learning Paths. An academic course is a specialized Learning Path, not a prerequisite for using StudyFlows.
2. Preserve the six-stage user-facing StudyFlow framework and drag-and-drop method customization.
3. Preserve the AI calendar as a flagship capability, including natural-language intent, multiple schedule alternatives, and scoped rescheduling.
4. Approve OR-Tools CP-SAT as the initial solver candidate, subject to benchmark evaluation and independent validation.
5. Approve rules-first mastery estimation; evaluate BKT when sufficient evidence exists.
6. Approve evaluation of FSRS for applicable retention tasks.
7. Approve evaluation of SymPy and deterministic validation.
8. Retain PostgreSQL and the modular monolith. Evaluate pgvector only when justified.
9. Retain Capacitor; do not undertake an unnecessary native rewrite.
10. Approve proposed navigation as a usability hypothesis.
11. Adopt three-stage work-package governance for substantial changes.
12. Initial marketing beachhead: college STEM students, while maintaining universal product architecture from the beginning.
3. Commercial amendment
Replace the former Plus/Pro pricing assumptions with the following current pricing hypotheses:
- StudyFlows Calendar: $4.99/month.
- StudyFlows Complete: $8.99/month, including the calendar and learning platform.
- Evaluate a full-access free trial for both capabilities.
- Proposed trial duration: 14 days.
- Evaluate a limited permanent free tier and annual subscriptions.
Annual prices of $39.99 for Calendar and $79.99 for Complete remain hypotheses pending owner confirmation and cost/retention data.

Do not finalize pricing, payment-provider integration, platform fees, or usage allowances without owner approval.

Introduce cost and usage accounting early enough to validate these prices.
4. Owner decisions
OD-01: Approve Phase 0 planning pack conditional on this amendment.

OD-02: Amend the initial work-package sequence as specified below.

OD-03: Approve immediate session recovery, followed by secure sessions and revocation.

OD-04: Allow existing localStorage only as a temporary controlled-remediation exception. Require secure session storage before broader beta. Prohibit shared production browser bearer tokens.

OD-05: Preserve compatibility temporarily; shorten access-token lifetime once refresh and revocation are implemented and deployment configuration is verified.

OD-06: Disable unauthorized passwordless account claiming in production. Preserve existing account data and require an authorized recovery process.

OD-07: Prefer institution-authorized OAuth or permitted PAT. Do not expand session-cookie capture without authorization and security review.

OD-08: Disable unofficial QR/mobile verification unless institutionally authorized. Enforce restrictions server-side.

OD-09: Retain local storage for private beta only with verified database-and-file backup recovery. Do not enable incomplete S3 functionality.

OD-10: Select one stable HTTPS production origin after verifying campus connectivity, certificates, API routing, OAuth callbacks and TestFlight compatibility.

OD-11: Retain Capacitor remote WebView with demonstrated origin and native bridge restrictions.

OD-12: Retain courses as a compatibility facade. Define authoritative fields, institutional identity, ownership, transactional synchronization, deletion and rollback semantics.

OD-13: Approve six-stage compatibility mapping for new templates. Preserve historical runs and existing in-progress sequence semantics.

OD-14: Approve targeted remediation as the default for new StudyFlows.

OD-15: Retain Cursor as an adapter only subject to enforced tool, filesystem, network, tenant and cost boundaries.

OD-16: Preserve the manual calendar; develop AI scheduling as the parallel flagship workstream after the secure foundation gate.

OD-17: Approve completion terminology. Grade forecasting requires reliable grading data.

OD-18: Begin privacy and data-processing review before inviting external users. Do not make unsupported compliance claims.

OD-19: Pin compatible CI runner and Playwright versions, use frozen dependencies and require production-equivalent bearer E2E coverage.

OD-20: PR #1 may merge separately as a baseline-specific functionality reference after normal review.
5. Required planning-pack amendments
A. Register all newly identified security findings:
- JWT token-purpose confusion and key separation.
- OAuth-state single-use and replay protection.
- Canvas outbound destination validation and credential forwarding restrictions.
- Rate-limit identity integrity and fail-open handling.
- Enforced AI execution boundaries.
- Shared browser/server bearer-token fallbacks.
- Reproducible dependency installation.
- Deployment health-check failures and temporary secret handling.
B. Correct audit descriptions:
- S3 includes actual put/delete operations but lacks complete dependencies and content retrieval.
- infra/aws/last-deploy.json contains infrastructure metadata, not the signing secrets identified in the audit warning.
- Secret-bearing deployment scripts and SSH host verification are separate risks.
- Secret regeneration is a confirmed code behavior, but has not been established as the cause of the observed TestFlight failure.
C. Strengthen Learning Path migration:
- Transactional course/path consistency.
- Institution-scoped external identifiers.
- Cross-user association prevention.
- Explicit deletion semantics.
- Data-preserving rollback.
- No fabricated mastery or learning events.
D. Strengthen StudyFlow design:
- Distinct method definition, template instance, runtime instance and assessment-attempt identities.
- Support duplicate methods without collisions.
- Preserve legacy in-progress flows.
- Resolve multi-device migration conflicts.
- Introduce basic learning-event capture in M2 rather than deferring all event infrastructure to M5.
E. Strengthen AI calendar design:
- Find a spot must move no existing activities.
- Local, daily, weekly and full replanning must enforce their approved scopes.
- Distinguish feasible, optimal, infeasible, unknown/timeout, invalid and stale outcomes.
- Independently validate task coverage, effort, deadlines, locks, dependencies and rescheduling scope.
- Correct M6 dependencies to distinguish basic integration from mastery-aware scheduling.
F. Complete the traceability matrix:
- Explicitly map every requirement to its responsible work package or cross-cutting governance control.
- Assign acceptance and test identifiers.
- Record implementation and verification evidence.
- Do not mark requirements implemented merely because they are documented.
6. Revised work-package sequence
Reconcile these proposed package identifiers with the existing tracker:
0. Immediate production-risk containment assessment.
1. WP-P0-CI-01 — CI restoration and bearer test harness.
2. WP-P0-AUTH-01 — Session validation and recovery.
3. WP-P0-AUTH-02A — Account-claim lockdown and token-purpose validation.
4. WP-P0-OPS-01 — Private infrastructure, reproducible deployment, canonical origin.
5. WP-P0-OPS-02 — Stable secrets, separated keys and credential migration.
6. WP-P0-STO-01 — Local storage durability and restore verification.
7. WP-P0-SEC-01 — Canvas authorization, credential security and outbound request validation.
8. WP-P0-SEC-02 — Rate limiting, abuse prevention and browser/native security.
9. WP-P0-AI-01 — AI isolation and cost controls.
10. WP-P0-AUTH-03 — Secure session lifecycle, refresh and revocation.
11. WP-P0-REL-01 — Independent foundation and release-readiness verification.
12. WP-P1-LP-01 — Universal Learning Path schema and migration.
13. WP-P1-SF-01 and WP-P1-CAL-01 — Parallel learning and scheduling foundations.
Define hard dependencies and identify safe parallel work.

Establish separate gates for development verification readiness, secure feature-development readiness, and external-beta readiness.

Do not treat an unresolved critical security exposure as an acceptable ordinary beta limitation. Disable affected functionality if remediation is not yet complete.
7. WP-P0-CI-01 — Immediate authorization
Prepare the Stage 1 implementation plan for WP-P0-CI-01.

Scope:
- Repair Python package import handling in both API test invocations.
- Establish a supported Playwright/runner combination.
- Enforce reproducible dependency installation.
- Preserve existing development-mode E2E coverage.
- Correct frontend/API authentication-mode mismatches in test environments.
- Introduce isolated production-equivalent bearer E2E coverage.
- Verify registration, login, protected access and unauthorized-request rejection.
- Preserve migrations, Postgres test coverage, worker smoke tests, lint, typecheck and build.
- Ensure failures remain blocking.
Do not implement the full session-recovery redesign in CI-01.

Do not weaken existing tests to obtain green CI.

Stage 1 deliverables:
1. Pinned base identity.
2. Exact implementation scope and file allowlist.
3. Requirement-to-control-to-test matrix.
4. Reproduction of baseline CI failures.
5. Proposed remediation.
6. Positive, negative and regression test matrix.
7. Dependency and runner configuration.
8. Explicit exclusions.
9. Rollback strategy.
10. Stage 2 acceptance gates.
Return the Stage 1 plan for independent review before implementation.

Production: NO_GO.

Phase 0: OPEN.

No feature-development authorization beyond the approved work-package scope.

15. Final recommendation
I am satisfied with the fundamental product direction established by PR #2.

I would not send Cursor back to redesign StudyFlows from scratch.

The coding agent did a good job of translating our discussions into a recognizable architecture. Its strongest decisions are retaining the current stack, adopting universal Learning Paths, preserving the six-stage StudyFlow, and separating AI language interpretation from mathematical schedule optimization.

The main weaknesses are in security boundaries, migration integrity, test coverage, and work-package acceptance criteria.

Those are correctable.

I would proceed with WP-P0-CI-01 immediately while incorporating the planning amendments. Once the foundation is verified, I would prioritize parallel development of the AI calendar and the customizable learning framework. Those are the features most likely to differentiate StudyFlows commercially.

Review limitations: I independently retrieved the pinned PR and its planning documents, inspected relevant baseline code, and confirmed the two CI failures from GitHub Actions job logs. I did not execute the application test suites, perform live penetration testing, inspect your Lightsail instance, or reproduce the specific TestFlight failure on your iPad. The additional security findings are source-code findings requiring controlled verification and remediation. No repository, PR, deployment, or production configuration was modified.
