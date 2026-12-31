# WP-P2-INTG-01 Stage 1 plan — Canvas/syllabus/calendars/notes

**Depends:** SEC-01, M1. Implemented against current Canvas OAuth/sync without expanding cookie/QR.  
**Requirements:** SF-CAN-001, SF-SYL-001, SF-CAL-013, SF-UX-005, SF-GRD-001, SF-RES-001, SF-SRC-001

## In scope

- Canvas iCal / ICS calendar-feed import (approved path). Parse uploaded ICS; optional HTTPS fetch only for allowlisted Canvas hosts. Duplicate prevention by UID.
- Official-style read-only ICS import for other calendars. No external writes.
- Syllabus extraction produces a review draft; nothing is authoritative until the user approves.
- Grade forecast only when actual scores exist. Completion stays labeled as completion.
- Preserve notes/PDF/handwriting paths; no cookie/QR changes.
- Resource type listing remains universal; search stays on existing FTS/hybrid path.

## Out of scope

- Expanding Canvas cookie capture or QR/`mobile_verify`
- Production deploy, live TAMU credentials in CI
- Google/Apple/Outlook write access

## Rollback

Revert INTG-01 commits. Existing Canvas OAuth remains.
