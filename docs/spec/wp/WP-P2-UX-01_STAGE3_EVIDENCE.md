# WP-P2-UX-01 Stage 3 evidence

**Package:** Dashboard, nav, workspace, accessibility  
**Branch:** `cursor/wp-p2-ux-01-172b`  
**Stacked on:** `cursor/wp-p2-com-01-172b`  
**Plan:** [`WP-P2-UX-01_STAGE1_PLAN.md`](WP-P2-UX-01_STAGE1_PLAN.md)  
**Date:** 2026-12-31

## Commands and results

| Command | Result |
| --- | --- |
| `pnpm lint` | passed (existing hook warnings only) |
| `pnpm --filter @planner/web typecheck` | passed |
| `pnpm --filter @planner/web build` | passed; `/`, `/learning-paths`, `/study`, `/library`, `/insights`, `/settings` emitted |
| Local Playwright walkthrough | passed: Today questions, approved nav, Learning Paths, Library Resources/Search, Settings accessibility |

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

- GitHub Actions on the candidate SHA after restacking onto COM-01, which is rebased onto `main` (`3d6af0e`)
- Full Playwright CI suite
- iPad device / VoiceOver pass

Do not mark unexecuted checks passed.

## Known limitations

- Learning Paths currently lists courses as the OD-12 compatibility facade. Full Learning Path schema is WP-P1-LP-01.
- Six-stage builder and AI calendar UI are later packages.
- COM-01 must merge before this package can rebase onto `main`.

## Release recommendation

Ready for review after COM-01. Do not merge until COM-01 is on `main` and required checks pass. Do not deploy.
