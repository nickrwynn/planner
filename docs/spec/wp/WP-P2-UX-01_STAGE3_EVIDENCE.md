# WP-P2-UX-01 Stage 3 evidence

**Package:** Dashboard, nav, workspace, accessibility  
**Branch:** `cursor/wp-p2-ux-01-172b`  
**Baseline:** `f26181387b7d6c33333267ffa00172988aba280d`  
**Plan:** [`WP-P2-UX-01_STAGE1_PLAN.md`](WP-P2-UX-01_STAGE1_PLAN.md)  
**Date:** 2026-12-31

## Commands and results

| Command | Result |
| --- | --- |
| `pnpm lint` | passed (existing hook warnings only) |
| `pnpm --filter @planner/web typecheck` | passed |
| `pnpm --filter @planner/web build` | passed; `/`, `/paths`, `/study`, `/library`, `/insights`, `/settings` emitted |
| `python3 -m pytest -q` in `apps/api` | **334 passed** |
| Playwright dev discovery | 82 tests |
| Local Playwright walkthrough | passed: Today questions, approved nav, Learning Paths, Library Resources/Search, Settings accessibility; nonacademic path continuation opens `/paths/{id}` |

## Acceptance checklist

| ID | Result |
| --- | --- |
| T-UX-001 Today answers five questions | passed in local UI walkthrough |
| T-UX-002 approved primary nav | passed |
| T-UX-003 workspace collapse and focused mode | implemented; study-flows toolbar controls added |
| T-UX-006 accessibility without disclosure | passed: skip link, text size, contrast preset, reduced motion, no disability prompt |
| Regression `/courses` and `/calendar` | passed in local walkthrough |

New e2e spec `apps/web/e2e/ux-nav.spec.ts` was added. Existing Dashboard heading assertions were updated to Today so they still check the home page. No tests were skipped or deleted.

## Not executed here

- GitHub Actions on the candidate SHA after rebasing onto `main` (`f261813`)
- Full Playwright CI suite
- iPad device / VoiceOver pass

Do not mark unexecuted checks passed.

## Known limitations

- Learning Paths now opens the LP-01 `/paths` UI. `/learning-paths` redirects there.
- Today’s “What should I learn?” list uses `/learning-paths`, including nonacademic paths, and continuation links open the specific path or course.
- Six-stage builder and AI calendar UI are later packages.

## Release recommendation

Ready for review. Do not merge until required checks pass. Do not deploy.
