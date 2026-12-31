# WP-P2-INTG-01 owner runbook

No production deploy, secret rotation, or Canvas cookie/QR change is performed here.

When releasing:
1. Keep current Canvas OAuth and existing cookie/QR paths as-is.
2. Users can paste a Canvas calendar ICS export into `/integrations/calendar/ics`.
3. Review syllabus drafts before treating dates as authoritative.
4. Do not present completion percentages as academic grades.

TAMU authorization for cookie/QR remains an owner-only decision. Live Canvas feed fetch stays disabled until outbound allowlisting is verified in SEC-01.
