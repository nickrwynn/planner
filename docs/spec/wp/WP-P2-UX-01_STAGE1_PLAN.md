# WP-P2-UX-01 Stage 1 plan

**Status:** Stage 1 plan for implementation  
**Package:** Dashboard, nav, workspace, accessibility  
**Depends (tracker):** M1 started. Learning Paths are not on `main`. Implement against current courses as the compatibility facade (OD-12).  
**Stacked on:** `cursor/wp-p2-com-01-172b` so Settings/billing from COM-01 stay reachable. Rebase onto `main` after COM-01 merges.  
**This document does not deploy or change Canvas cookie/QR.**

## 1. Scope

- SF-UX-001: Today dashboard answers what to do, what to learn, what next, progress, and schedule realism.
- SF-UX-002: Primary nav Today, Calendar, Learning Paths, Study, Library, Insights. Settings stays secondary.
- SF-UX-003: Study workspace gains collapsible side pane and focused modes.
- SF-UX-006: Accessibility controls available without disability disclosure: typography, high contrast, reduced motion, skip link, keyboard-reachable nav.

Keep `/courses`, `/resources`, `/notebooks`, `/notes`, `/search`, `/tasks`, `/study-lab` working. Courses remain the academic Learning Path facade until LP-01 lands.

## 2. File allowlist

- `docs/spec/wp/WP-P2-UX-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P2-UX-01_STAGE3_EVIDENCE.md`
- `apps/web/app/page.tsx`
- `apps/web/app/settings/page.tsx`
- `apps/web/app/learning-paths/page.tsx`
- `apps/web/app/study/page.tsx`
- `apps/web/app/library/page.tsx`
- `apps/web/app/insights/page.tsx`
- `apps/web/app/courses/page.tsx` (Canvas/settings links only)
- `apps/web/components/AppNav.tsx`
- `apps/web/components/app-shell.tsx`
- `apps/web/components/appearance-settings.tsx`
- `apps/web/lib/a11y.ts`
- `apps/web/app/layout.tsx` (skip-link target / a11y boot only)
- `apps/web/app/globals.css`
- `apps/web/app/courses/[id]/study-flows/page.tsx` (collapse + focused mode controls only)
- `apps/web/e2e/full-flow.spec.ts`, `a11y.spec.ts`, `ipad-web-smoke.spec.ts` — update expected Today/nav labels; preserve assertions
- `apps/web/e2e/ux-nav.spec.ts` (new)

No API schema changes. No iOS build bump. No Canvas expansion.

## 3. Tests

| ID | Case | Expected |
| --- | --- | --- |
| T-UX-001 | Today dashboard | five priority questions visible; empty states present |
| T-UX-002 | Primary nav | Today, Calendar, Learning Paths, Study, Library, Insights |
| T-UX-003 | Study workspace | collapse control and focused-mode control present |
| T-UX-006 | Accessibility | skip link; settings expose type size, contrast, reduced motion without disclosure |
| Regression | existing `/courses` and calendar routes | still render |

## 4. Rollback

Revert the UX-01 commits. COM-01 billing remains if already merged.

## 5. Exclusions

Learning Path schema, six-stage builder, AI calendar, Canvas cookie/QR expansion, production deploy.
